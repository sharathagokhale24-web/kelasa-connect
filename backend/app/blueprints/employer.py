from datetime import date, timedelta
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func
from app.extensions import db
from app.models import (
    Application,
    Job,
    JobSkill,
    Location,
    Report,
    Review,
    Skill,
    User,
    Worker,
    WorkerSkill,
    utcnow,
)
from app.services.matching import compute_worker_job_match, recommend_workers
from app.services.security import (
    accept_application_atomically,
    can_view_contact,
    log_activity,
    role_required,
)
from app.services.validators import (
    clean_text,
    parse_iso_date,
    parse_positive_int,
    parse_wage,
)

employer_bp = Blueprint("employer", __name__, url_prefix="/employer")


@employer_bp.route("/dashboard")
@role_required("employer")
def dashboard():
    employer = current_user.employer_profile
    jobs = Job.query.filter_by(employer_id=employer.employer_id).order_by(Job.created_at.desc()).all()

    job_cards = []
    new_apps_total = 0
    hired_total = 0
    open_jobs_count = 0
    for job in jobs:
        pending_count = sum(1 for a in job.applications if a.status == "pending" and a.initiated_by == "worker")
        new_apps_total += pending_count
        hired_total += int(job.workers_hired or 0)
        if job.status == "open":
            open_jobs_count += 1
        job_cards.append({"job": job, "pending_apps": pending_count})

    return render_template(
        "employer/dashboard.html",
        employer=employer,
        job_cards=job_cards,
        summary={
            "open_jobs": open_jobs_count,
            "new_applications": new_apps_total,
            "hired_total": hired_total,
        },
    )


@employer_bp.route("/jobs/new", methods=["GET", "POST"])
@role_required("employer")
def post_job():
    employer = current_user.employer_profile
    locations = Location.query.order_by(Location.district, Location.area_name).all()
    skills = Skill.query.filter_by(is_active=True).order_by(Skill.skill_id).all()

    # Enforce active job cap for unverified employers
    max_unverified = current_app.config.get("UNVERIFIED_MAX_ACTIVE_JOBS", 2)
    active_count = Job.query.filter(
        Job.employer_id == employer.employer_id,
        Job.status.in_(("open", "pending_review")),
    ).count()
    if not employer.is_verified and active_count >= max_unverified:
        flash(
            f"Unverified accounts can have at most {max_unverified} active jobs while waiting for verification.",
            "warning",
        )
        return redirect(url_for("employer.dashboard"))

    form_data = {
        "duration_days": "1",
        "workers_needed": "1",
        "start_date": date.today().isoformat(),
        "location_id": str(employer.location_id),
        "selected_skill_ids": [],
    }

    if request.method == "POST":
        form_data = request.form.to_dict(flat=True)
        selected_ids = [int(sid) for sid in request.form.getlist("skill_ids") if str(sid).isdigit()]
        form_data["selected_skill_ids"] = selected_ids

        title = clean_text(request.form.get("title"), 120)
        description = clean_text(request.form.get("description"), 1500)
        location_id = parse_positive_int(request.form.get("location_id"), 1, 100000)
        site_address = clean_text(request.form.get("site_address"), 255)
        daily_wage = parse_wage(
            request.form.get("daily_wage"),
            current_app.config.get("MIN_DAILY_WAGE", 100),
            current_app.config.get("MAX_DAILY_WAGE", 50000),
        )
        duration_days = parse_positive_int(request.form.get("duration_days"), 1, 365)
        workers_needed = parse_positive_int(request.form.get("workers_needed"), 1, 500)
        start_date = parse_iso_date(request.form.get("start_date")) or date.today()

        errors = {}
        if len(title) < 3:
            errors["title"] = "Please enter a clear job title (at least 3 characters)."
        valid_skills = (
            Skill.query.filter(Skill.skill_id.in_(selected_ids), Skill.is_active.is_(True)).all()
            if selected_ids
            else []
        )
        if not valid_skills:
            errors["skill_ids"] = "Please select at least one required skill."
        location = db.session.get(Location, location_id) if location_id else None
        if not location:
            errors["location_id"] = "Please choose the work area."
        if daily_wage is None:
            errors["daily_wage"] = "Please enter a valid daily wage (₹100 to ₹50,000)."
        if duration_days is None:
            errors["duration_days"] = "Duration must be between 1 and 365 days."
        if workers_needed is None:
            errors["workers_needed"] = "Workers needed must be between 1 and 500."

        if errors:
            return render_template(
                "employer/job_form.html",
                job=None,
                locations=locations,
                skills=skills,
                errors=errors,
                form_data=form_data,
            ), 400

        expiry_days = current_app.config.get("DEFAULT_JOB_EXPIRY_DAYS", 30)

        job = Job(
            employer_id=employer.employer_id,
            title=title,
            description=description or None,
            location_id=location.location_id,
            site_address=site_address or employer.address,
            daily_wage=daily_wage,
            duration_days=duration_days,
            start_date=start_date,
            workers_needed=workers_needed,
            status="pending_review",
            expires_at=max(start_date, date.today()) + timedelta(days=expiry_days),
        )
        from app.services.verification import auto_screen_job
        approved, is_flagged, flag_reason = auto_screen_job(job, employer)
        job.status = "open" if approved else "pending_review"
        job.is_flagged = is_flagged
        job.flag_reason = flag_reason

        db.session.add(job)
        db.session.flush()

        for skill in valid_skills:
            db.session.add(JobSkill(job_id=job.job_id, skill_id=skill.skill_id))

        log_activity("job_posted", f"Employer #{employer.employer_id} posted job #{job.job_id} ({job.status}).")
        db.session.commit()

        if approved:
            flash("Job passed automatic safety checks and is now live for nearby workers!", "success")
        elif is_flagged:
            flash(f"Job held for quick admin review: {flag_reason}", "warning")
        else:
            flash("Job submitted! It will go live once your account review finishes.", "info")
        return redirect(url_for("employer.job_detail", job_id=job.job_id))

    return render_template(
        "employer/job_form.html",
        job=None,
        locations=locations,
        skills=skills,
        errors={},
        form_data=form_data,
    )


@employer_bp.route("/jobs/<int:job_id>")
@role_required("employer")
def job_detail(job_id: int):
    employer = current_user.employer_profile
    job = db.session.get(Job, job_id)
    if not job or job.employer_id != employer.employer_id:
        abort(403)

    app_items = []
    for app_row in sorted(job.applications, key=lambda a: a.created_at, reverse=True):
        reveal = can_view_contact(current_user, app_row)
        review_done = Review.query.filter_by(
            application_id=app_row.application_id,
            reviewer_user_id=current_user.user_id,
        ).first() is not None
        worker_avg = (
            db.session.query(func.avg(Review.rating))
            .filter(Review.reviewee_user_id == app_row.worker.user_id)
            .scalar()
        )
        app_items.append({
            "app": app_row,
            "reveal_contact": reveal,
            "worker_phone": app_row.worker.user.phone if reveal else None,
            "review_done": review_done,
            "worker_avg_rating": round(float(worker_avg), 1) if worker_avg else None,
        })

    matching_workers = recommend_workers(job, limit=15) if job.is_open_for_applications else []

    return render_template(
        "employer/job_detail.html",
        job=job,
        app_items=app_items,
        matching_workers=matching_workers,
    )


@employer_bp.route("/jobs/<int:job_id>/edit", methods=["GET", "POST"])
@role_required("employer")
def edit_job(job_id: int):
    employer = current_user.employer_profile
    job = db.session.get(Job, job_id)
    if not job or job.employer_id != employer.employer_id:
        abort(403)

    locations = Location.query.order_by(Location.district, Location.area_name).all()
    skills = Skill.query.filter_by(is_active=True).order_by(Skill.skill_id).all()
    form_data = {
        "title": job.title,
        "description": job.description or "",
        "location_id": str(job.location_id),
        "site_address": job.site_address or "",
        "daily_wage": str(int(job.daily_wage)),
        "duration_days": str(job.duration_days),
        "workers_needed": str(job.workers_needed),
        "start_date": job.start_date.isoformat() if job.start_date else date.today().isoformat(),
        "selected_skill_ids": list(job.skill_ids),
    }

    if request.method == "POST":
        form_data = request.form.to_dict(flat=True)
        selected_ids = [int(sid) for sid in request.form.getlist("skill_ids") if str(sid).isdigit()]
        form_data["selected_skill_ids"] = selected_ids

        title = clean_text(request.form.get("title"), 120)
        description = clean_text(request.form.get("description"), 1500)
        location_id = parse_positive_int(request.form.get("location_id"), 1, 100000)
        site_address = clean_text(request.form.get("site_address"), 255)
        daily_wage = parse_wage(request.form.get("daily_wage"), 100, 50000)
        duration_days = parse_positive_int(request.form.get("duration_days"), 1, 365)
        workers_needed = parse_positive_int(request.form.get("workers_needed"), max(1, int(job.workers_hired)), 500)
        start_date = parse_iso_date(request.form.get("start_date")) or job.start_date

        errors = {}
        if len(title) < 3:
            errors["title"] = "Please enter a clear job title (at least 3 characters)."
        valid_skills = Skill.query.filter(Skill.skill_id.in_(selected_ids), Skill.is_active.is_(True)).all() if selected_ids else []
        if not valid_skills:
            errors["skill_ids"] = "Please select at least one required skill."
        if not location_id or not db.session.get(Location, location_id):
            errors["location_id"] = "Please choose the work area."
        if daily_wage is None:
            errors["daily_wage"] = "Please enter a valid daily wage (₹100 to ₹50,000)."
        if duration_days is None:
            errors["duration_days"] = "Duration must be between 1 and 365 days."
        if workers_needed is None:
            errors["workers_needed"] = f"Workers needed must be between {max(1, int(job.workers_hired))} and 500."

        if errors:
            return render_template("employer/job_form.html", job=job, locations=locations, skills=skills, errors=errors, form_data=form_data), 400

        job.title = title
        job.description = description or None
        job.location_id = location_id
        job.site_address = site_address or None
        job.daily_wage = daily_wage
        job.duration_days = duration_days
        job.workers_needed = workers_needed
        job.start_date = start_date

        # Re-screen edited content so clean jobs stay live and scams get flagged.
        from app.services.verification import auto_screen_job
        approved, is_flagged, flag_reason = auto_screen_job(job, employer)
        job.is_flagged = is_flagged
        job.flag_reason = flag_reason
        if job.status not in ("closed", "removed"):
            if not approved:
                job.status = "pending_review"
            elif job.workers_hired >= job.workers_needed:
                job.status = "filled"
            else:
                job.status = "open"

        JobSkill.query.filter_by(job_id=job.job_id).delete()
        for skill in valid_skills:
            db.session.add(JobSkill(job_id=job.job_id, skill_id=skill.skill_id))

        log_activity("job_edited", f"Employer #{employer.employer_id} edited job #{job.job_id} ({job.status}).")
        db.session.commit()
        if is_flagged:
            flash(f"Job updated and held for admin review: {flag_reason}", "warning")
        else:
            flash("Job updated successfully.", "success")
        return redirect(url_for("employer.job_detail", job_id=job.job_id))

    return render_template("employer/job_form.html", job=job, locations=locations, skills=skills, errors={}, form_data=form_data)


@employer_bp.route("/jobs/<int:job_id>/close", methods=["POST"])
@role_required("employer")
def close_job(job_id: int):
    employer = current_user.employer_profile
    job = db.session.get(Job, job_id)
    if not job or job.employer_id != employer.employer_id:
        abort(403)
    job.status = "closed"
    log_activity("job_closed", f"Employer #{employer.employer_id} closed job #{job.job_id}.")
    db.session.commit()
    flash("Job closed. It will no longer appear to new workers.", "info")
    return redirect(url_for("employer.job_detail", job_id=job.job_id))


@employer_bp.route("/applications/<int:app_id>/<decision>", methods=["POST"])
@role_required("employer")
def decide_application(app_id: int, decision: str):
    employer = current_user.employer_profile
    app_row = db.session.get(Application, app_id)
    if not app_row or app_row.job.employer_id != employer.employer_id:
        abort(403)
    if decision not in ("accept", "reject"):
        abort(400)

    if decision == "accept":
        ok, msg = accept_application_atomically(app_row)
        if not ok:
            flash(msg, "warning")
            return redirect(url_for("employer.job_detail", job_id=app_row.job_id))
        log_activity("application_accepted", f"Employer #{employer.employer_id} accepted application #{app_id} for job #{app_row.job_id}.")
        db.session.commit()
        flash("Worker accepted! Their phone number is now unlocked below.", "success")
    else:
        if app_row.status != "pending":
            flash("This application was already processed.", "warning")
            return redirect(url_for("employer.job_detail", job_id=app_row.job_id))
        app_row.status = "rejected"
        app_row.decided_at = utcnow()
        log_activity("application_rejected", f"Employer #{employer.employer_id} rejected application #{app_id}.")
        db.session.commit()
        flash("Application marked as not selected.", "info")
    return redirect(url_for("employer.job_detail", job_id=app_row.job_id))


@employer_bp.route("/jobs/<int:job_id>/invite/<int:worker_id>", methods=["POST"])
@role_required("employer")
def invite_worker(job_id: int, worker_id: int):
    employer = current_user.employer_profile
    job = db.session.get(Job, job_id)
    worker = db.session.get(Worker, worker_id)
    if not job or job.employer_id != employer.employer_id:
        abort(403)
    if not worker or not worker.user.is_active:
        abort(404)
    if not job.is_open_for_applications:
        flash("Only open jobs with vacancies can send invitations.", "warning")
        return redirect(url_for("employer.job_detail", job_id=job.job_id))

    existing = Application.query.filter_by(job_id=job.job_id, worker_id=worker.worker_id).first()
    if existing and existing.status != "withdrawn":
        flash("This worker already has an application or invitation for this job.", "info")
        return redirect(url_for("employer.job_detail", job_id=job.job_id))

    match = compute_worker_job_match(worker, job, enforce_hard_filters=False)
    message = clean_text(request.form.get("message"), 255)
    if existing and existing.status == "withdrawn":
        existing.status = "pending"
        existing.initiated_by = "employer"
        existing.match_score = match.score if match else None
        existing.message = message or None
        existing.created_at = utcnow()
        existing.decided_at = None
    else:
        db.session.add(
            Application(
                job_id=job.job_id,
                worker_id=worker.worker_id,
                initiated_by="employer",
                status="pending",
                match_score=match.score if match else None,
                message=message or None,
            )
        )
    log_activity("worker_invited", f"Employer #{employer.employer_id} invited worker #{worker.worker_id} to job #{job.job_id}.")
    db.session.commit()
    flash(f"Invitation sent to {worker.full_name}! Phone unlocks once they accept.", "success")
    return redirect(url_for("employer.job_detail", job_id=job.job_id))


@employer_bp.route("/workers")
@role_required("employer")
def find_workers():
    employer = current_user.employer_profile
    skill_id = parse_positive_int(request.args.get("skill_id"), 1, 100000)
    location_id = parse_positive_int(request.args.get("location_id"), 1, 100000)
    available_only = request.args.get("available_only") == "1"

    query = (
        db.session.query(Worker)
        .join(User, Worker.user_id == User.user_id)
        .filter(User.is_active_account.is_(True), User.is_deleted.is_(False))
    )
    if skill_id:
        query = query.join(WorkerSkill, Worker.worker_id == WorkerSkill.worker_id).filter(WorkerSkill.skill_id == skill_id)
    if location_id:
        query = query.filter(Worker.location_id == location_id)
    if available_only:
        query = query.filter(Worker.availability_status == "available")

    workers = query.distinct().order_by(Worker.created_at.desc()).all()
    open_jobs = Job.query.filter_by(employer_id=employer.employer_id, status="open").all()
    skills = Skill.query.filter_by(is_active=True).order_by(Skill.skill_id).all()
    locations = Location.query.order_by(Location.district, Location.area_name).all()

    return render_template(
        "employer/find_workers.html",
        workers=workers,
        open_jobs=open_jobs,
        skills=skills,
        locations=locations,
        filters={"skill_id": skill_id, "location_id": location_id, "available_only": available_only},
    )


@employer_bp.route("/profile", methods=["GET", "POST"])
@role_required("employer")
def profile():
    employer = current_user.employer_profile
    locations = Location.query.order_by(Location.district, Location.area_name).all()

    if request.method == "POST":
        contact_name = clean_text(request.form.get("contact_name"), 100)
        org_name = clean_text(request.form.get("org_name"), 120)
        employer_type = request.form.get("employer_type", employer.employer_type)
        location_id = parse_positive_int(request.form.get("location_id"), 1, 100000)
        address = clean_text(request.form.get("address"), 255)

        if len(contact_name) < 2 or not location_id:
            flash("Please provide your name and area.", "danger")
            return render_template("employer/profile.html", employer=employer, locations=locations), 400

        employer.contact_name = contact_name
        employer.org_name = org_name or None
        employer.employer_type = employer_type if employer_type in ("household", "contractor", "business") else "household"
        employer.location_id = location_id
        employer.address = address or None
        db.session.commit()
        flash("Employer profile updated.", "success")
        return redirect(url_for("employer.profile"))

    return render_template("employer/profile.html", employer=employer, locations=locations)


@employer_bp.route("/applications/<int:app_id>/review", methods=["POST"])
@role_required("employer")
def review_worker(app_id: int):
    employer = current_user.employer_profile
    app_row = db.session.get(Application, app_id)
    if not app_row or app_row.job.employer_id != employer.employer_id or app_row.status != "accepted":
        abort(403)

    rating = parse_positive_int(request.form.get("rating"), 1, 5)
    comment = clean_text(request.form.get("comment"), 255)
    if not rating:
        flash("Please choose a rating between 1 and 5.", "warning")
        return redirect(url_for("employer.job_detail", job_id=app_row.job_id))

    existing = Review.query.filter_by(
        application_id=app_row.application_id,
        reviewer_user_id=current_user.user_id,
    ).first()
    if existing:
        flash("You already rated this worker for this job.", "info")
        return redirect(url_for("employer.job_detail", job_id=app_row.job_id))

    db.session.add(
        Review(
            application_id=app_row.application_id,
            reviewer_user_id=current_user.user_id,
            reviewee_user_id=app_row.worker.user_id,
            rating=rating,
            comment=comment or None,
        )
    )
    log_activity("review_submitted", f"Employer rated worker #{app_row.worker_id} ({rating}/5).")
    db.session.commit()
    flash("Worker rating saved!", "success")
    return redirect(url_for("employer.job_detail", job_id=app_row.job_id))


@employer_bp.route("/workers/<int:worker_id>/report", methods=["POST"])
@role_required("employer")
def report_worker(worker_id: int):
    worker = db.session.get(Worker, worker_id)
    if not worker:
        abort(404)
    reason = request.form.get("reason", "other")
    if reason not in ("fake_job", "asked_for_money", "harassment", "wrong_information", "other"):
        reason = "other"
    details = clean_text(request.form.get("details"), 500)
    db.session.add(
        Report(
            reporter_user_id=current_user.user_id,
            target_user_id=worker.user_id,
            reason=reason,
            details=details or None,
        )
    )
    log_activity("report_submitted", f"Employer reported worker #{worker.worker_id} ({reason}).")
    db.session.commit()
    flash("Report submitted to the admin team.", "info")
    return redirect(request.referrer or url_for("employer.dashboard"))
