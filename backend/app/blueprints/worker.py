from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func
from app.extensions import db
from app.models import (
    Application,
    Job,
    Location,
    Report,
    Review,
    Skill,
    WorkerSkill,
    utcnow,
)
from app.services.matching import compute_worker_job_match, recommend_jobs
from app.services.security import (
    accept_application_atomically,
    can_view_contact,
    check_and_auto_hide_job,
    log_activity,
    role_required,
)
from app.services.validators import (
    clean_phone,
    clean_text,
    is_valid_phone,
    parse_iso_date,
    parse_positive_int,
    parse_wage,
)

worker_bp = Blueprint("worker", __name__, url_prefix="/worker")


@worker_bp.route("/dashboard")
@role_required("worker")
def dashboard():
    worker = current_user.worker_profile
    recommended = recommend_jobs(worker, limit=5)

    my_apps = Application.query.filter_by(worker_id=worker.worker_id).all()
    counts = {
        "pending": sum(1 for a in my_apps if a.status == "pending" and a.initiated_by == "worker"),
        "accepted": sum(1 for a in my_apps if a.status == "accepted"),
        "rejected": sum(1 for a in my_apps if a.status == "rejected"),
        "invitations": sum(1 for a in my_apps if a.status == "pending" and a.initiated_by == "employer"),
    }

    avg_rating = (
        db.session.query(func.avg(Review.rating))
        .filter(Review.reviewee_user_id == current_user.user_id)
        .scalar()
    )

    return render_template(
        "worker/dashboard.html",
        worker=worker,
        recommended=recommended,
        counts=counts,
        avg_rating=round(float(avg_rating), 1) if avg_rating else None,
    )


@worker_bp.route("/jobs")
@role_required("worker")
def jobs_for_you():
    worker = current_user.worker_profile
    recommended = recommend_jobs(worker, limit=50)
    return render_template("worker/jobs_for_you.html", worker=worker, recommended=recommended)


@worker_bp.route("/availability", methods=["POST"])
@role_required("worker")
def toggle_availability():
    worker = current_user.worker_profile
    data = request.get_json(silent=True) or {}
    requested_status = data.get("status")
    if requested_status in ("available", "busy"):
        worker.availability_status = requested_status
    else:
        worker.availability_status = "busy" if worker.availability_status == "available" else "available"
    db.session.commit()
    return jsonify({
        "ok": True,
        "status": worker.availability_status,
        "message": "Status updated to " + ("Available" if worker.availability_status == "available" else "Busy"),
    })


@worker_bp.route("/jobs/<int:job_id>/apply", methods=["POST"])
@role_required("worker")
def apply_job(job_id: int):
    worker = current_user.worker_profile
    job = db.session.get(Job, job_id)
    if not job or not job.is_open_for_applications:
        flash("Sorry, this job is no longer accepting applications.", "warning")
        return redirect(url_for("main.jobs"))

    message = clean_text(request.form.get("message"), 255)
    existing = Application.query.filter_by(job_id=job.job_id, worker_id=worker.worker_id).first()

    if existing:
        if existing.status == "withdrawn":
            match = compute_worker_job_match(worker, job, enforce_hard_filters=False)
            existing.status = "pending"
            existing.initiated_by = "worker"
            existing.message = message or existing.message
            existing.match_score = match.score if match else None
            existing.created_at = utcnow()
            existing.decided_at = None
            log_activity("application_reopened", f"Worker #{worker.worker_id} re-applied to job #{job.job_id}.")
            db.session.commit()
            flash("Application sent again! We'll show employer contact once accepted.", "success")
            return redirect(url_for("worker.applications"))
        flash("You already have an application or invitation for this job.", "warning")
        return redirect(url_for("main.job_detail", job_id=job.job_id))

    match = compute_worker_job_match(worker, job, enforce_hard_filters=False)
    app_row = Application(
        job_id=job.job_id,
        worker_id=worker.worker_id,
        initiated_by="worker",
        status="pending",
        match_score=match.score if match else None,
        message=message or None,
    )
    db.session.add(app_row)
    log_activity("application_created", f"Worker #{worker.worker_id} applied to job #{job.job_id}.")
    db.session.commit()
    flash("Applied successfully! You will see the phone number once the employer accepts.", "success")
    return redirect(url_for("worker.applications"))


@worker_bp.route("/applications")
@role_required("worker")
def applications():
    worker = current_user.worker_profile
    status_filter = request.args.get("status", "all")

    query = Application.query.filter_by(worker_id=worker.worker_id).order_by(Application.created_at.desc())
    if status_filter == "invitations":
        query = query.filter_by(initiated_by="employer", status="pending")
    elif status_filter in ("pending", "accepted", "rejected", "withdrawn"):
        query = query.filter_by(status=status_filter)

    rows = query.all()
    items = []
    for app_row in rows:
        reveal = can_view_contact(current_user, app_row)
        review_done = Review.query.filter_by(
            application_id=app_row.application_id,
            reviewer_user_id=current_user.user_id,
        ).first() is not None
        items.append({
            "app": app_row,
            "reveal_contact": reveal,
            "employer_phone": app_row.job.employer.user.phone if reveal else None,
            "site_address": app_row.job.site_address if reveal else None,
            "review_done": review_done,
        })

    return render_template("worker/applications.html", items=items, status_filter=status_filter)


@worker_bp.route("/applications/<int:app_id>/withdraw", methods=["POST"])
@role_required("worker")
def withdraw_application(app_id: int):
    worker = current_user.worker_profile
    app_row = db.session.get(Application, app_id)
    if not app_row or app_row.worker_id != worker.worker_id:
        abort(403)
    if app_row.status != "pending":
        flash("Only waiting applications can be withdrawn.", "warning")
        return redirect(url_for("worker.applications"))

    app_row.status = "withdrawn"
    app_row.decided_at = utcnow()
    log_activity("application_withdrawn", f"Worker #{worker.worker_id} withdrew application #{app_id}.")
    db.session.commit()
    flash("Application withdrawn.", "info")
    return redirect(url_for("worker.applications"))


@worker_bp.route("/invitations/<int:app_id>/<decision>", methods=["POST"])
@role_required("worker")
def respond_invitation(app_id: int, decision: str):
    worker = current_user.worker_profile
    app_row = db.session.get(Application, app_id)
    if not app_row or app_row.worker_id != worker.worker_id or app_row.initiated_by != "employer":
        abort(403)
    if decision not in ("accept", "reject"):
        abort(400)

    if decision == "accept":
        ok, msg = accept_application_atomically(app_row)
        if not ok:
            flash(msg, "warning")
            return redirect(url_for("worker.applications"))
        log_activity("invitation_accepted", f"Worker #{worker.worker_id} accepted invite #{app_id} for job #{app_row.job_id}.")
        db.session.commit()
        flash("Offer accepted! Employer phone number and site address are now unlocked.", "success")
    else:
        if app_row.status != "pending":
            flash("This invitation was already answered.", "warning")
            return redirect(url_for("worker.applications"))
        app_row.status = "rejected"
        app_row.decided_at = utcnow()
        log_activity("invitation_rejected", f"Worker #{worker.worker_id} declined invite #{app_id}.")
        db.session.commit()
        flash("Invitation declined.", "info")
    return redirect(url_for("worker.applications"))


@worker_bp.route("/profile", methods=["GET", "POST"])
@role_required("worker")
def profile():
    worker = current_user.worker_profile
    locations = Location.query.order_by(Location.district, Location.area_name).all()
    skills = Skill.query.filter_by(is_active=True).order_by(Skill.skill_id).all()
    existing_exp = {link.skill_id: link.years_experience for link in worker.skill_links}

    if request.method == "POST":
        full_name = clean_text(request.form.get("full_name"), 100)
        location_id = parse_positive_int(request.form.get("location_id"), 1, 100000)
        max_travel_km = parse_positive_int(request.form.get("max_travel_km"), 1, 100) or 15
        expected_wage = parse_wage(request.form.get("expected_daily_wage"), 100, 50000)
        availability_status = request.form.get("availability_status", "available")
        available_from = parse_iso_date(request.form.get("available_from"))
        bio = clean_text(request.form.get("bio"), 300)
        emergency_name = clean_text(request.form.get("emergency_contact_name"), 100)
        emergency_raw = request.form.get("emergency_contact_phone", "").strip()
        emergency_phone = clean_phone(emergency_raw) if emergency_raw else None
        selected_ids = [int(sid) for sid in request.form.getlist("skill_ids") if str(sid).isdigit()]

        if len(full_name) < 2 or not location_id or expected_wage is None or not selected_ids:
            flash("Please fill in your name, area, expected daily wage, and at least one skill.", "danger")
            return render_template(
                "worker/profile.html",
                worker=worker,
                locations=locations,
                skills=skills,
                existing_exp=existing_exp,
            ), 400

        if emergency_phone and not is_valid_phone(emergency_phone):
            flash("Emergency contact must be a valid 10-digit mobile number.", "danger")
            return render_template(
                "worker/profile.html",
                worker=worker,
                locations=locations,
                skills=skills,
                existing_exp=existing_exp,
            ), 400

        worker.full_name = full_name
        worker.location_id = location_id
        worker.max_travel_km = max_travel_km
        worker.expected_daily_wage = expected_wage
        worker.availability_status = availability_status if availability_status in ("available", "busy") else "available"
        worker.available_from = available_from
        worker.bio = bio or None
        worker.emergency_contact_name = emergency_name or None
        worker.emergency_contact_phone = emergency_phone

        WorkerSkill.query.filter_by(worker_id=worker.worker_id).delete()
        valid_skills = Skill.query.filter(Skill.skill_id.in_(selected_ids), Skill.is_active.is_(True)).all()
        for skill in valid_skills:
            exp = parse_positive_int(request.form.get(f"exp_{skill.skill_id}"), 0, 50)
            db.session.add(
                WorkerSkill(
                    worker_id=worker.worker_id,
                    skill_id=skill.skill_id,
                    years_experience=exp if exp is not None else 0,
                )
            )
        log_activity("worker_profile_updated", f"Worker #{worker.worker_id} updated profile.")
        db.session.commit()
        flash("Profile saved! Your job matches have been updated.", "success")
        return redirect(url_for("worker.profile"))

    return render_template(
        "worker/profile.html",
        worker=worker,
        locations=locations,
        skills=skills,
        existing_exp=existing_exp,
    )


@worker_bp.route("/jobs/<int:job_id>/report", methods=["POST"])
@role_required("worker")
def report_job(job_id: int):
    job = db.session.get(Job, job_id)
    if not job:
        abort(404)

    reason = request.form.get("reason", "other")
    if reason not in ("fake_job", "asked_for_money", "harassment", "wrong_information", "other"):
        reason = "other"
    details = clean_text(request.form.get("details"), 500)

    report = Report(
        reporter_user_id=current_user.user_id,
        target_job_id=job.job_id,
        target_user_id=job.employer.user_id,
        reason=reason,
        details=details or None,
    )
    db.session.add(report)
    db.session.flush()
    hidden = check_and_auto_hide_job(job.job_id)
    log_activity("report_submitted", f"Report filed on job #{job.job_id} ({reason}).")
    db.session.commit()

    if hidden:
        flash("Thank you. Multiple reports were received, so this job is now hidden for admin review.", "info")
    else:
        flash("Thank you for reporting. Our admin team will review this job.", "info")
    return redirect(url_for("main.job_detail", job_id=job.job_id))


@worker_bp.route("/applications/<int:app_id>/review", methods=["POST"])
@role_required("worker")
def review_employer(app_id: int):
    worker = current_user.worker_profile
    app_row = db.session.get(Application, app_id)
    if not app_row or app_row.worker_id != worker.worker_id or app_row.status != "accepted":
        abort(403)

    rating = parse_positive_int(request.form.get("rating"), 1, 5)
    comment = clean_text(request.form.get("comment"), 255)
    if not rating:
        flash("Please pick a star rating from 1 to 5.", "warning")
        return redirect(url_for("worker.applications"))

    existing = Review.query.filter_by(
        application_id=app_row.application_id,
        reviewer_user_id=current_user.user_id,
    ).first()
    if existing:
        flash("You already rated this employer for this job.", "info")
        return redirect(url_for("worker.applications"))

    db.session.add(
        Review(
            application_id=app_row.application_id,
            reviewer_user_id=current_user.user_id,
            reviewee_user_id=app_row.job.employer.user_id,
            rating=rating,
            comment=comment or None,
        )
    )
    log_activity("review_submitted", f"Worker rated employer for job #{app_row.job_id} ({rating}/5).")
    db.session.commit()
    flash("Thank you for leaving a rating!", "success")
    return redirect(url_for("worker.applications"))
