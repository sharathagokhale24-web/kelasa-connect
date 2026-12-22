from urllib.parse import urlparse
from flask import Blueprint, abort, current_app, redirect, render_template, request, session, url_for
from flask_login import current_user
from sqlalchemy import func
from app.extensions import db
from app.i18n import SUPPORTED_LANGUAGES
from app.models import Application, Employer, Job, JobSkill, Location, Review, Skill, User, Worker
from app.services.location import haversine_km
from app.services.matching import compute_worker_job_match
from app.services.security import can_view_contact, log_activity
from app.services.validators import parse_positive_int, parse_wage

main_bp = Blueprint("main", __name__)


def _is_safe_next_url(target: str | None) -> bool:
    if not target:
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == "" and target.startswith("/")


@main_bp.route("/")
def index():
    skills = Skill.query.filter_by(is_active=True).order_by(Skill.skill_id).all()
    stats = {
        "open_jobs": Job.query.filter(Job.status == "open", Job.workers_hired < Job.workers_needed).count(),
        "workers": Worker.query.join(User).filter(User.is_active_account.is_(True), User.is_deleted.is_(False)).count(),
        "verified_employers": Employer.query.filter_by(verification_status="verified").count(),
    }
    return render_template("main/index.html", skills=skills, stats=stats)


@main_bp.route("/lang/<lang_code>")
def set_language(lang_code: str):
    if lang_code in SUPPORTED_LANGUAGES:
        session["lang"] = lang_code
        if current_user.is_authenticated:
            current_user.language = lang_code
            db.session.commit()
    next_url = request.args.get("next") or request.referrer
    if _is_safe_next_url(next_url):
        return redirect(next_url)
    return redirect(url_for("main.index"))


@main_bp.route("/jobs")
def jobs():
    skill_id = parse_positive_int(request.args.get("skill_id"), 1, 100000)
    location_id = parse_positive_int(request.args.get("location_id"), 1, 100000)
    max_distance = parse_positive_int(request.args.get("max_km"), 1, 200)
    min_wage = parse_wage(request.args.get("min_wage"), 0, 100000)
    search_q = (request.args.get("q") or "").strip()[:80]
    page = parse_positive_int(request.args.get("page"), 1, 10000) or 1

    query = (
        db.session.query(Job)
        .join(Employer, Job.employer_id == Employer.employer_id)
        .join(User, Employer.user_id == User.user_id)
        .filter(
            Job.status == "open",
            Job.workers_hired < Job.workers_needed,
            User.is_active_account.is_(True),
            User.is_deleted.is_(False),
        )
    )

    if skill_id:
        query = query.join(JobSkill, Job.job_id == JobSkill.job_id).filter(JobSkill.skill_id == skill_id)
    if location_id:
        query = query.filter(Job.location_id == location_id)
    if min_wage is not None:
        query = query.filter(Job.daily_wage >= min_wage)
    if search_q:
        pattern = f"%{search_q}%"
        query = query.filter(Job.title.ilike(pattern) | Job.description.ilike(pattern))

    all_jobs = query.distinct().order_by(Job.created_at.desc()).all()

    worker = current_user.worker_profile if current_user.is_authenticated and current_user.role == "worker" else None
    ref_location = None
    if location_id:
        ref_location = db.session.get(Location, location_id)
    elif worker and worker.location:
        ref_location = worker.location

    enriched = []
    for job in all_jobs:
        if job.is_expired:
            continue
        distance_km = None
        if ref_location and job.location:
            distance_km = haversine_km(
                ref_location.latitude, ref_location.longitude,
                job.location.latitude, job.location.longitude,
            )
            if max_distance and distance_km > max_distance:
                continue

        match_info = None
        if worker:
            match_info = compute_worker_job_match(worker, job, enforce_hard_filters=False)
        enriched.append({
            "job": job,
            "distance_km": distance_km,
            "match": match_info,
        })

    # If worker is browsing without explicit location filter, float best matches slightly
    if worker and not search_q and not max_distance:
        enriched.sort(
            key=lambda item: (item["match"].score if item["match"] else 0, item["job"].created_at),
            reverse=True,
        )

    per_page = current_app.config.get("JOBS_PER_PAGE", 12)
    total_count = len(enriched)
    total_pages = max(1, (total_count + per_page - 1) // per_page)
    page = min(page, total_pages)
    start = (page - 1) * per_page
    page_items = enriched[start : start + per_page]

    # Wage transparency insight: average posted daily wage for selected skill (or overall open jobs)
    avg_query = db.session.query(func.avg(Job.daily_wage)).filter(Job.status == "open")
    if skill_id:
        avg_query = avg_query.join(JobSkill, Job.job_id == JobSkill.job_id).filter(JobSkill.skill_id == skill_id)
    avg_wage = avg_query.scalar()

    skills = Skill.query.filter_by(is_active=True).order_by(Skill.skill_id).all()
    locations = Location.query.order_by(Location.district, Location.area_name).all()

    return render_template(
        "main/jobs.html",
        items=page_items,
        total_count=total_count,
        page=page,
        total_pages=total_pages,
        skills=skills,
        locations=locations,
        avg_wage=round(float(avg_wage)) if avg_wage else None,
        filters={
            "skill_id": skill_id,
            "location_id": location_id,
            "max_km": max_distance,
            "min_wage": request.args.get("min_wage", ""),
            "q": search_q,
        },
    )


@main_bp.route("/jobs/<int:job_id>")
def job_detail(job_id: int):
    job = db.session.get(Job, job_id)
    if not job:
        abort(404)

    is_admin = current_user.is_authenticated and current_user.role == "admin"
    is_owner = (
        current_user.is_authenticated
        and current_user.role == "employer"
        and job.employer.user_id == current_user.user_id
    )
    worker = current_user.worker_profile if current_user.is_authenticated and current_user.role == "worker" else None

    application = None
    if worker:
        application = Application.query.filter_by(job_id=job.job_id, worker_id=worker.worker_id).first()

    # Non-open jobs are visible only to admin, job owner, or a worker who already applied.
    if job.status in ("pending_review", "removed") and not (is_admin or is_owner or application):
        abort(404)

    reveal_contact = is_admin or is_owner or can_view_contact(current_user, application)
    if reveal_contact and worker and application and application.status == "accepted":
        log_activity(
            "contact_viewed",
            f"Worker #{worker.worker_id} viewed employer contact for job #{job.job_id}.",
        )
        db.session.commit()

    match_info = None
    distance_km = None
    if worker and worker.location and job.location:
        distance_km = haversine_km(
            worker.location.latitude, worker.location.longitude,
            job.location.latitude, job.location.longitude,
        )
        match_info = compute_worker_job_match(worker, job, enforce_hard_filters=False)

    # Employer rating summary (stretch feature)
    emp_rating = (
        db.session.query(func.avg(Review.rating), func.count(Review.review_id))
        .filter(Review.reviewee_user_id == job.employer.user_id)
        .first()
    )
    employer_avg_rating = round(float(emp_rating[0]), 1) if emp_rating and emp_rating[0] else None
    employer_review_count = emp_rating[1] if emp_rating else 0

    existing_review = None
    if application and application.status == "accepted" and current_user.is_authenticated:
        existing_review = Review.query.filter_by(
            application_id=application.application_id,
            reviewer_user_id=current_user.user_id,
        ).first()

    return render_template(
        "main/job_detail.html",
        job=job,
        application=application,
        match=match_info,
        distance_km=distance_km,
        reveal_contact=reveal_contact,
        employer_phone=job.employer.user.phone if reveal_contact else None,
        exact_address=job.site_address if reveal_contact else None,
        is_owner=is_owner,
        is_admin=is_admin,
        employer_avg_rating=employer_avg_rating,
        employer_review_count=employer_review_count,
        existing_review=existing_review,
    )


@main_bp.route("/help")
def help_page():
    return render_template("main/help.html")


@main_bp.route("/privacy")
def privacy_page():
    return render_template("main/privacy.html")
