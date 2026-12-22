from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
from app.extensions import db
from app.i18n import current_language
from app.models import Employer, Location, Skill, User, Worker, WorkerSkill, utcnow
from app.services.security import (
    clear_failed_attempts,
    is_rate_limited,
    log_activity,
    record_failed_attempt,
)
from app.services.validators import (
    clean_phone,
    clean_text,
    is_valid_phone,
    parse_iso_date,
    parse_positive_int,
    parse_wage,
    validate_password,
)

auth_bp = Blueprint("auth", __name__)


def _redirect_by_role(user: User):
    if user.role == "worker":
        return redirect(url_for("worker.dashboard"))
    if user.role == "employer":
        return redirect(url_for("employer.dashboard"))
    return redirect(url_for("admin.dashboard"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return _redirect_by_role(current_user)

    phone_value = ""
    if request.method == "POST":
        phone_value = clean_phone(request.form.get("phone"))
        password = request.form.get("password") or ""
        rate_key = f"login:{request.remote_addr}:{phone_value or 'any'}"

        if is_rate_limited(rate_key):
            flash("Too many failed login attempts. Please wait 1 minute and try again.", "danger")
            return render_template("auth/login.html", phone=phone_value), 429

        if not is_valid_phone(phone_value) or not password:
            record_failed_attempt(rate_key)
            flash("Please enter a valid 10-digit mobile number and password.", "danger")
            return render_template("auth/login.html", phone=phone_value), 400

        user = User.query.filter_by(phone=phone_value).first()
        if not user or user.is_deleted or not user.check_password(password):
            record_failed_attempt(rate_key)
            flash("Incorrect mobile number or password.", "danger")
            return render_template("auth/login.html", phone=phone_value), 401

        if not user.is_active_account:
            flash("Your account is currently suspended. Please contact the admin team.", "danger")
            return render_template("auth/login.html", phone=phone_value), 403

        clear_failed_attempts(rate_key)
        user.last_login = utcnow()
        session["lang"] = user.language
        log_activity("user_login", f"{user.role} logged in.", user_id=user.user_id)
        db.session.commit()

        login_user(user, remember=bool(request.form.get("remember")))
        flash(f"Welcome back, {user.display_name}!", "success")
        return _redirect_by_role(user)

    return render_template("auth/login.html", phone=phone_value)


@auth_bp.route("/logout")
def logout():
    if current_user.is_authenticated:
        log_activity("user_logout", f"{current_user.role} logged out.")
        db.session.commit()
    logout_user()
    flash("You have been logged out safely.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/register/worker", methods=["GET", "POST"])
def register_worker():
    if current_user.is_authenticated:
        return _redirect_by_role(current_user)

    locations = Location.query.order_by(Location.district, Location.area_name).all()
    skills = Skill.query.filter_by(is_active=True).order_by(Skill.skill_id).all()
    form_data = {}

    if request.method == "POST":
        form_data = request.form.to_dict(flat=True)
        selected_skill_ids = [
            int(sid) for sid in request.form.getlist("skill_ids") if str(sid).isdigit()
        ]
        form_data["selected_skill_ids"] = selected_skill_ids

        errors = {}
        phone = clean_phone(request.form.get("phone"))
        password = request.form.get("password") or ""
        full_name = clean_text(request.form.get("full_name"), 100)
        location_raw = request.form.get("location_id")
        from app.seed_defaults import DISTRICT_CENTERS, resolve_or_create_location
        location, loc_err = resolve_or_create_location(
            location_raw,
            request.form.get("custom_area"),
            request.form.get("custom_district"),
        )
        max_travel_km = parse_positive_int(request.form.get("max_travel_km"), 1, 100) or 15
        expected_wage = parse_wage(
            request.form.get("expected_daily_wage"),
            current_app.config.get("MIN_DAILY_WAGE", 100),
            current_app.config.get("MAX_DAILY_WAGE", 50000),
        )
        availability_status = request.form.get("availability_status", "available")
        available_from = parse_iso_date(request.form.get("available_from"))
        emergency_name = clean_text(request.form.get("emergency_contact_name"), 100)
        emergency_phone_raw = request.form.get("emergency_contact_phone", "").strip()
        emergency_phone = clean_phone(emergency_phone_raw) if emergency_phone_raw else None
        consent = request.form.get("consent") == "on"

        if not is_valid_phone(phone):
            errors["phone"] = "Mobile number must have 10 digits starting with 6, 7, 8, or 9."
        elif User.query.filter_by(phone=phone).first():
            errors["phone"] = "This mobile number is already registered. Please log in."

        ok_pw, pw_err = validate_password(password, current_app.config.get("MIN_PASSWORD_LENGTH", 8))
        if not ok_pw:
            errors["password"] = pw_err

        if len(full_name) < 2:
            errors["full_name"] = "Please enter your full name."

        if loc_err or not location:
            errors["location_id"] = loc_err or "Please choose your home area."

        valid_skills = Skill.query.filter(Skill.skill_id.in_(selected_skill_ids), Skill.is_active.is_(True)).all() if selected_skill_ids else []
        if not valid_skills:
            errors["skill_ids"] = "Please tap at least one skill you know."

        if expected_wage is None:
            errors["expected_daily_wage"] = "Please enter a valid daily wage (₹100 to ₹50,000)."

        if availability_status not in ("available", "busy"):
            availability_status = "available"

        if emergency_phone and not is_valid_phone(emergency_phone):
            errors["emergency_contact_phone"] = "Emergency contact must be a 10-digit mobile number."

        if not consent:
            errors["consent"] = "Please confirm that you understand how your details are used."

        if errors:
            db.session.rollback()
            return render_template(
                "auth/register_worker.html",
                locations=locations,
                districts=list(DISTRICT_CENTERS.keys()),
                skills=skills,
                errors=errors,
                form_data=form_data,
            ), 400

        user = User(
            phone=phone,
            role="worker",
            language=current_language(),
            consent_given_at=utcnow(),
            last_login=utcnow(),
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        worker = Worker(
            user_id=user.user_id,
            full_name=full_name,
            location_id=location.location_id,
            max_travel_km=max_travel_km,
            expected_daily_wage=expected_wage,
            availability_status=availability_status,
            available_from=available_from,
            emergency_contact_name=emergency_name or None,
            emergency_contact_phone=emergency_phone,
        )
        db.session.add(worker)
        db.session.flush()

        for skill in valid_skills:
            exp_val = parse_positive_int(request.form.get(f"exp_{skill.skill_id}"), 0, 50)
            db.session.add(
                WorkerSkill(
                    worker_id=worker.worker_id,
                    skill_id=skill.skill_id,
                    years_experience=exp_val if exp_val is not None else 0,
                )
            )

        log_activity("worker_registered", f"Worker {full_name} registered.", user_id=user.user_id)
        db.session.commit()

        login_user(user)
        flash("Account created! Here are the best jobs matching your skills.", "success")
        return redirect(url_for("worker.dashboard"))

    from app.seed_defaults import DISTRICT_CENTERS
    return render_template(
        "auth/register_worker.html",
        locations=locations,
        districts=list(DISTRICT_CENTERS.keys()),
        skills=skills,
        errors={},
        form_data={"max_travel_km": "15", "availability_status": "available", "selected_skill_ids": []},
    )


@auth_bp.route("/register/employer", methods=["GET", "POST"])
def register_employer():
    if current_user.is_authenticated:
        return _redirect_by_role(current_user)

    from app.seed_defaults import DISTRICT_CENTERS, resolve_or_create_location
    from app.services.verification import auto_verify_employer

    locations = Location.query.order_by(Location.district, Location.area_name).all()
    form_data = {"employer_type": "household"}

    if request.method == "POST":
        form_data = request.form.to_dict(flat=True)
        errors = {}

        phone = clean_phone(request.form.get("phone"))
        password = request.form.get("password") or ""
        contact_name = clean_text(request.form.get("contact_name"), 100)
        org_name = clean_text(request.form.get("org_name"), 120)
        employer_type = request.form.get("employer_type", "household")
        location, loc_err = resolve_or_create_location(
            request.form.get("location_id"),
            request.form.get("custom_area"),
            request.form.get("custom_district"),
        )
        address = clean_text(request.form.get("address"), 255)
        consent = request.form.get("consent") == "on"

        if not is_valid_phone(phone):
            errors["phone"] = "Mobile number must have 10 digits starting with 6, 7, 8, or 9."
        elif User.query.filter_by(phone=phone).first():
            errors["phone"] = "This mobile number is already registered. Please log in."

        ok_pw, pw_err = validate_password(password, current_app.config.get("MIN_PASSWORD_LENGTH", 8))
        if not ok_pw:
            errors["password"] = pw_err

        if len(contact_name) < 2:
            errors["contact_name"] = "Please enter your name."

        if employer_type not in ("household", "contractor", "business"):
            employer_type = "household"

        if loc_err or not location:
            errors["location_id"] = loc_err or "Please choose your area."

        if not consent:
            errors["consent"] = "Please confirm that you understand how your details are used."

        if errors:
            db.session.rollback()
            return render_template(
                "auth/register_employer.html",
                locations=locations,
                districts=list(DISTRICT_CENTERS.keys()),
                errors=errors,
                form_data=form_data,
            ), 400

        user = User(
            phone=phone,
            role="employer",
            language=current_language(),
            consent_given_at=utcnow(),
            last_login=utcnow(),
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        employer = Employer(
            user_id=user.user_id,
            contact_name=contact_name,
            org_name=org_name or None,
            employer_type=employer_type,
            location_id=location.location_id,
            address=address or None,
            verification_status="pending",
        )
        db.session.add(employer)
        db.session.flush()

        verified, note = auto_verify_employer(employer, user)
        log_activity("employer_registered", f"Employer {org_name or contact_name} registered ({employer.verification_status}).", user_id=user.user_id)
        db.session.commit()

        login_user(user)
        if verified:
            flash("Account created and automatically verified! You can post jobs right away.", "success")
        else:
            flash("Account created! A quick admin review is needed before your jobs go live (you can post up to 2 jobs now).", "info")
        return redirect(url_for("employer.dashboard"))

    return render_template(
        "auth/register_employer.html",
        locations=locations,
        districts=list(DISTRICT_CENTERS.keys()),
        errors={},
        form_data=form_data,
    )


@auth_bp.route("/account/delete", methods=["POST"])
@login_required
def delete_account():
    """Soft-delete and anonymize personal data to honor DPDP deletion requests safely."""
    if current_user.role == "admin":
        flash("Admin accounts cannot be self-deleted.", "warning")
        return redirect(url_for("admin.dashboard"))

    user = db.session.get(User, current_user.user_id)
    uid = user.user_id
    user.phone = f"del_{uid}_{int(utcnow().timestamp())}"[:15]
    user.email = None
    user.is_active_account = False
    user.is_deleted = True

    if user.worker_profile:
        user.worker_profile.full_name = "Deleted Worker"
        user.worker_profile.bio = None
        user.worker_profile.emergency_contact_name = None
        user.worker_profile.emergency_contact_phone = None
    if user.employer_profile:
        user.employer_profile.contact_name = "Deleted Employer"
        user.employer_profile.org_name = None
        user.employer_profile.address = None
        for job in user.employer_profile.jobs:
            if job.status in ("open", "pending_review"):
                job.status = "closed"

    log_activity("account_deleted", f"User #{uid} anonymized and deactivated on request.", user_id=uid)
    db.session.commit()
    logout_user()
    flash("Your personal data has been removed and your account is closed.", "info")
    return redirect(url_for("main.index"))
