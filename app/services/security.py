import time
from collections import defaultdict
from functools import wraps
from threading import Lock
from flask import abort, current_app, flash, redirect, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import case, update
from app.extensions import db
from app.models import ActivityLog, Application, Job, Report, utcnow

# Thread-safe in-memory login rate limiter (swap to Redis if scaling to multiple workers).
_failed_attempts: dict[str, list[float]] = defaultdict(list)
_rate_lock = Lock()


def _prune(key: str, window_seconds: int, now: float) -> list[float]:
    cutoff = now - window_seconds
    recent = [ts for ts in _failed_attempts.get(key, []) if ts >= cutoff]
    if recent:
        _failed_attempts[key] = recent
    else:
        _failed_attempts.pop(key, None)
    return recent


def is_rate_limited(key: str) -> bool:
    max_attempts = current_app.config.get("LOGIN_MAX_ATTEMPTS", 5)
    window = current_app.config.get("LOGIN_WINDOW_SECONDS", 60)
    with _rate_lock:
        recent = _prune(key, window, time.monotonic())
        return len(recent) >= max_attempts


def record_failed_attempt(key: str) -> None:
    window = current_app.config.get("LOGIN_WINDOW_SECONDS", 60)
    now = time.monotonic()
    with _rate_lock:
        recent = _prune(key, window, now)
        recent.append(now)
        _failed_attempts[key] = recent


def clear_failed_attempts(key: str) -> None:
    with _rate_lock:
        _failed_attempts.pop(key, None)


def reset_rate_limiter() -> None:
    """Helper for tests."""
    with _rate_lock:
        _failed_attempts.clear()


def role_required(*roles: str):
    """Ensure the authenticated user belongs to one of the allowed roles (403 otherwise)."""
    def decorator(view_fn):
        @wraps(view_fn)
        @login_required
        def wrapped(*args, **kwargs):
            if not current_user.is_active:
                flash("Your account has been suspended. Please contact support.", "danger")
                return redirect(url_for("auth.logout"))
            if current_user.role not in roles:
                abort(403)
            return view_fn(*args, **kwargs)
        return wrapped
    return decorator


def log_activity(action: str, details: str = "", user_id: int | None = None) -> None:
    """Record an auditable event in activity_log without breaking the caller."""
    try:
        uid = user_id
        if uid is None and current_user and getattr(current_user, "is_authenticated", False):
            uid = current_user.user_id
        entry = ActivityLog(
            user_id=uid,
            action=action[:60],
            details=(details or "")[:255],
        )
        db.session.add(entry)
    except Exception:
        # Never crash core UX if audit logging encounters a transient issue.
        pass


def can_view_contact(viewer_user, application: Application | None) -> bool:
    """Server-side gate controlling whether phone numbers & site addresses are revealed."""
    if not viewer_user or not getattr(viewer_user, "is_authenticated", False):
        return False
    if viewer_user.role == "admin":
        return True
    if not application or application.status != "accepted":
        return False
    is_worker_party = (
        viewer_user.role == "worker"
        and application.worker is not None
        and application.worker.user_id == viewer_user.user_id
    )
    is_employer_party = (
        viewer_user.role == "employer"
        and application.job is not None
        and application.job.employer is not None
        and application.job.employer.user_id == viewer_user.user_id
    )
    return is_worker_party or is_employer_party


def accept_application_atomically(application: Application) -> tuple[bool, str]:
    """Accept an application while guaranteeing workers_hired never exceeds workers_needed.

    Updates the application row conditionally first, then conditionally increments
    `jobs.workers_hired` inside the same transaction so concurrent acceptances cannot
    race past `workers_needed` on either SQLite or MySQL.
    """
    if application.status != "pending":
        return False, "This application is no longer pending."

    app_stmt = (
        update(Application)
        .where(
            Application.application_id == application.application_id,
            Application.status == "pending",
        )
        .values(status="accepted", decided_at=utcnow())
    )
    app_result = db.session.execute(app_stmt)
    if app_result.rowcount != 1:
        db.session.rollback()
        return False, "This application was already updated."

    job_stmt = (
        update(Job)
        .where(
            Job.job_id == application.job_id,
            Job.status == "open",
            Job.workers_hired < Job.workers_needed,
        )
        .values(
            workers_hired=Job.workers_hired + 1,
            status=case(
                (Job.workers_hired + 1 >= Job.workers_needed, "filled"),
                else_=Job.status,
            ),
        )
    )
    job_result = db.session.execute(job_stmt)
    if job_result.rowcount != 1:
        db.session.rollback()
        return False, "This job no longer has open vacancies."

    db.session.commit()
    db.session.refresh(application)
    db.session.refresh(application.job)
    return True, "accepted"


def check_and_auto_hide_job(job_id: int) -> bool:
    """Auto-hide a job to pending_review if N distinct users have reported it."""
    threshold = current_app.config.get("AUTO_HIDE_REPORT_THRESHOLD", 3)
    distinct_reporters = (
        db.session.query(db.func.count(db.func.distinct(Report.reporter_user_id)))
        .filter(
            Report.target_job_id == job_id,
            Report.status.in_(("open", "under_review")),
        )
        .scalar()
        or 0
    )
    if distinct_reporters >= threshold:
        job = db.session.get(Job, job_id)
        if job and job.status == "open":
            job.status = "pending_review"
            job.is_flagged = True
            job.flag_reason = f"Auto-hidden after {distinct_reporters} separate reports."
            log_activity(
                "job_auto_hidden",
                f"Job #{job.job_id} moved to review ({distinct_reporters} reports).",
            )
            return True
    return False
