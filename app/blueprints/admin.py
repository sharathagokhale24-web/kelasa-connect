from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from app.extensions import db
from app.models import (
    ActivityLog,
    Application,
    Employer,
    Job,
    Report,
    User,
    Worker,
    utcnow,
)
from app.services.security import log_activity, role_required
from app.services.validators import clean_text

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/")
@role_required("admin")
def dashboard():
    stats = {
        "workers": Worker.query.join(User).filter(User.is_deleted.is_(False)).count(),
        "employers": Employer.query.join(User).filter(User.is_deleted.is_(False)).count(),
        "open_jobs": Job.query.filter_by(status="open").count(),
        "pending_employers": Employer.query.filter_by(verification_status="pending").count(),
        "pending_jobs": Job.query.filter_by(status="pending_review").count(),
        "open_reports": Report.query.filter(Report.status.in_(("open", "under_review"))).count(),
        "accepted_apps": Application.query.filter_by(status="accepted").count(),
    }
    pending_employers = Employer.query.filter_by(verification_status="pending").order_by(Employer.created_at.asc()).limit(10).all()
    pending_jobs = Job.query.filter_by(status="pending_review").order_by(Job.created_at.asc()).limit(10).all()
    recent_logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(10).all()
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        pending_employers=pending_employers,
        pending_jobs=pending_jobs,
        recent_logs=recent_logs,
    )


@admin_bp.route("/employers")
@role_required("admin")
def employers():
    status = request.args.get("status", "all")
    query = Employer.query.order_by(Employer.created_at.desc())
    if status in ("pending", "verified", "rejected"):
        query = query.filter_by(verification_status=status)
    return render_template("admin/employers.html", employers=query.all(), status=status)


@admin_bp.route("/employers/<int:employer_id>/<action>", methods=["POST"])
@role_required("admin")
def verify_employer(employer_id: int, action: str):
    employer = db.session.get(Employer, employer_id)
    if not employer:
        abort(404)
    if action not in ("verify", "reject"):
        abort(400)

    admin_profile = current_user.admin_profile
    note = clean_text(request.form.get("note"), 255)
    employer.verification_status = "verified" if action == "verify" else "rejected"
    employer.verification_note = note or None
    employer.verified_by = admin_profile.admin_id if admin_profile else None
    employer.verified_at = utcnow()
    log_activity(f"employer_{action}d", f"Employer #{employer.employer_id} marked {employer.verification_status}.")
    db.session.commit()
    flash(f"Employer '{employer.display_title}' marked as {employer.verification_status}.", "success")
    return redirect(request.referrer or url_for("admin.employers"))


@admin_bp.route("/jobs")
@role_required("admin")
def jobs():
    status = request.args.get("status", "all")
    query = Job.query.order_by(Job.created_at.desc())
    if status in ("pending_review", "open", "filled", "closed", "removed"):
        query = query.filter_by(status=status)
    return render_template("admin/jobs.html", jobs=query.all(), status=status)


@admin_bp.route("/jobs/<int:job_id>/<action>", methods=["POST"])
@role_required("admin")
def moderate_job(job_id: int, action: str):
    job = db.session.get(Job, job_id)
    if not job:
        abort(404)
    reason = clean_text(request.form.get("reason"), 255)
    if action == "approve":
        job.status = "open" if job.workers_hired < job.workers_needed else "filled"
        job.is_flagged = False
        job.flag_reason = None
        job.removal_reason = None
        log_activity("job_approved", f"Job #{job.job_id} approved by admin.")
        flash(f"Job '{job.title}' approved and published.", "success")
    elif action == "remove":
        job.status = "removed"
        job.removal_reason = reason or "Removed by admin during moderation."
        log_activity("job_removed", f"Job #{job.job_id} removed: {job.removal_reason}")
        flash(f"Job '{job.title}' removed.", "warning")
    else:
        abort(400)
    db.session.commit()
    return redirect(request.referrer or url_for("admin.jobs"))


@admin_bp.route("/users")
@role_required("admin")
def users():
    role = request.args.get("role", "all")
    query = User.query.order_by(User.created_at.desc())
    if role in ("worker", "employer", "admin"):
        query = query.filter_by(role=role)
    return render_template("admin/users.html", users=query.all(), role=role)


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle_user_active(user_id: int):
    user = db.session.get(User, user_id)
    if not user:
        abort(404)
    if user.user_id == current_user.user_id:
        flash("You cannot suspend your own admin account.", "warning")
        return redirect(url_for("admin.users"))
    if user.is_deleted:
        flash("Deleted accounts cannot be reactivated.", "warning")
        return redirect(url_for("admin.users"))

    user.is_active_account = not user.is_active_account
    state_label = "reactivated" if user.is_active_account else "suspended"
    log_activity(f"user_{state_label}", f"User #{user.user_id} ({user.role}) {state_label}.")
    db.session.commit()
    flash(f"User {user.display_name} has been {state_label}.", "info")
    return redirect(request.referrer or url_for("admin.users"))


@admin_bp.route("/applications")
@role_required("admin")
def applications():
    rows = Application.query.order_by(Application.created_at.desc()).limit(200).all()
    return render_template("admin/applications.html", applications=rows)


@admin_bp.route("/reports")
@role_required("admin")
def reports():
    status = request.args.get("status", "all")
    query = Report.query.order_by(Report.created_at.desc())
    if status in ("open", "under_review", "resolved", "dismissed"):
        query = query.filter_by(status=status)
    return render_template("admin/reports.html", reports=query.all(), status=status)


@admin_bp.route("/reports/<int:report_id>/update", methods=["POST"])
@role_required("admin")
def update_report(report_id: int):
    report = db.session.get(Report, report_id)
    if not report:
        abort(404)
    new_status = request.form.get("status", "under_review")
    if new_status not in ("open", "under_review", "resolved", "dismissed"):
        abort(400)
    report.status = new_status
    report.admin_note = clean_text(request.form.get("admin_note"), 500) or report.admin_note
    report.handled_by = current_user.admin_profile.admin_id if current_user.admin_profile else None
    if new_status in ("resolved", "dismissed"):
        report.resolved_at = utcnow()
    log_activity("report_updated", f"Report #{report.report_id} marked {new_status}.")
    db.session.commit()
    flash(f"Report #{report.report_id} updated to {new_status.replace('_', ' ')}.", "success")
    return redirect(url_for("admin.reports"))


@admin_bp.route("/auto-screen", methods=["POST"])
@role_required("admin")
def auto_screen_pending():
    """Batch-run automated trust checks across all pending employers and jobs."""
    from app.services.verification import auto_screen_job, auto_verify_employer

    emp_verified = 0
    for emp in Employer.query.filter_by(verification_status="pending").all():
        ok, _ = auto_verify_employer(emp, emp.user)
        if ok:
            emp_verified += 1
    db.session.flush()

    jobs_approved = 0
    for job in Job.query.filter_by(status="pending_review").all():
        approved, is_flagged, flag_reason = auto_screen_job(job, job.employer)
        if approved:
            job.status = "open" if job.workers_hired < job.workers_needed else "filled"
            job.is_flagged = False
            job.flag_reason = None
            jobs_approved += 1
        else:
            job.is_flagged = is_flagged
            job.flag_reason = flag_reason

    log_activity(
        "auto_screen_batch",
        f"Auto-screened pending queue: {emp_verified} employers verified, {jobs_approved} jobs approved.",
    )
    db.session.commit()
    flash(
        f"Auto-check complete: {emp_verified} employer(s) verified and {jobs_approved} clean job(s) published. Remaining items need manual review.",
        "success",
    )
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/logs")
@role_required("admin")
def logs():
    entries = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(200).all()
    return render_template("admin/logs.html", entries=entries)
