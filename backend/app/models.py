from datetime import date, datetime, timezone
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash
from sqlalchemy import CheckConstraint, Index, UniqueConstraint
from app.extensions import db


def utcnow() -> datetime:
    """Return a timezone-naive UTC datetime compatible with both SQLite and MySQL."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# Association / junction tables as ORM models for extra attributes & explicit queries.
class WorkerSkill(db.Model):
    __tablename__ = "worker_skills"

    worker_id = db.Column(
        db.Integer, db.ForeignKey("workers.worker_id", ondelete="CASCADE"), primary_key=True
    )
    skill_id = db.Column(
        db.Integer, db.ForeignKey("skills.skill_id", ondelete="CASCADE"), primary_key=True
    )
    years_experience = db.Column(db.SmallInteger, nullable=False, default=0)

    worker = db.relationship("Worker", back_populates="skill_links")
    skill = db.relationship("Skill")


class JobSkill(db.Model):
    __tablename__ = "job_skills"

    job_id = db.Column(
        db.Integer, db.ForeignKey("jobs.job_id", ondelete="CASCADE"), primary_key=True
    )
    skill_id = db.Column(
        db.Integer, db.ForeignKey("skills.skill_id", ondelete="CASCADE"), primary_key=True
    )

    job = db.relationship("Job", back_populates="skill_links")
    skill = db.relationship("Skill")


class User(UserMixin, db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    phone = db.Column(db.String(15), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(
        db.Enum("worker", "employer", "admin", name="user_role", native_enum=False),
        nullable=False,
    )
    language = db.Column(
        db.Enum("en", "kn", name="user_language", native_enum=False),
        nullable=False,
        default="en",
    )
    is_active_account = db.Column("is_active", db.Boolean, nullable=False, default=True)
    is_deleted = db.Column(db.Boolean, nullable=False, default=False)
    consent_given_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    last_login = db.Column(db.DateTime, nullable=True)

    worker_profile = db.relationship(
        "Worker", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    employer_profile = db.relationship(
        "Employer", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    admin_profile = db.relationship(
        "Admin", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )

    def get_id(self) -> str:
        return str(self.user_id)

    @property
    def is_active(self) -> bool:
        return bool(self.is_active_account and not self.is_deleted)

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def display_name(self) -> str:
        if self.role == "worker" and self.worker_profile:
            return self.worker_profile.full_name
        if self.role == "employer" and self.employer_profile:
            return self.employer_profile.org_name or self.employer_profile.contact_name
        if self.role == "admin" and self.admin_profile:
            return self.admin_profile.full_name
        return self.phone

    @property
    def masked_phone(self) -> str:
        if not self.phone or len(self.phone) < 4:
            return "XXXXXXXXXX"
        if self.is_deleted:
            return "Deleted"
        return f"{self.phone[:2]}XXXXXX{self.phone[-2:]}"


class Location(db.Model):
    __tablename__ = "locations"
    __table_args__ = (
        UniqueConstraint("district", "area_name", name="uq_locations_district_area"),
        Index("idx_locations_lat_lng", "latitude", "longitude"),
    )

    location_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    area_name = db.Column(db.String(100), nullable=False)
    area_name_kn = db.Column(db.String(100), nullable=True)
    taluk = db.Column(db.String(80), nullable=False)
    district = db.Column(db.String(80), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)

    def localized_name(self, lang: str = "en") -> str:
        if lang == "kn" and self.area_name_kn:
            return self.area_name_kn
        return self.area_name


class Skill(db.Model):
    __tablename__ = "skills"

    skill_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name_en = db.Column(db.String(50), unique=True, nullable=False)
    name_kn = db.Column(db.String(50), nullable=False)
    icon = db.Column(db.String(40), nullable=False, default="wrench")
    typical_min_wage = db.Column(db.Numeric(8, 2), nullable=True)
    typical_max_wage = db.Column(db.Numeric(8, 2), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def localized_name(self, lang: str = "en") -> str:
        if lang == "kn" and self.name_kn:
            return self.name_kn
        return self.name_en


class Worker(db.Model):
    __tablename__ = "workers"

    worker_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), unique=True, nullable=False
    )
    full_name = db.Column(db.String(100), nullable=False)
    location_id = db.Column(
        db.Integer, db.ForeignKey("locations.location_id"), nullable=False
    )
    max_travel_km = db.Column(db.SmallInteger, nullable=False, default=15)
    expected_daily_wage = db.Column(db.Numeric(8, 2), nullable=False)
    availability_status = db.Column(
        db.Enum("available", "busy", name="worker_availability", native_enum=False),
        nullable=False,
        default="available",
    )
    available_from = db.Column(db.Date, nullable=True)
    bio = db.Column(db.String(300), nullable=True)
    emergency_contact_name = db.Column(db.String(100), nullable=True)
    emergency_contact_phone = db.Column(db.String(15), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="worker_profile")
    location = db.relationship("Location")
    skill_links = db.relationship(
        "WorkerSkill", back_populates="worker", cascade="all, delete-orphan"
    )
    applications = db.relationship("Application", back_populates="worker")

    @property
    def skill_ids(self) -> set[int]:
        return {link.skill_id for link in self.skill_links}

    @property
    def skills(self) -> list[Skill]:
        return [link.skill for link in self.skill_links if link.skill]


class Employer(db.Model):
    __tablename__ = "employers"

    employer_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), unique=True, nullable=False
    )
    contact_name = db.Column(db.String(100), nullable=False)
    org_name = db.Column(db.String(120), nullable=True)
    employer_type = db.Column(
        db.Enum("household", "contractor", "business", name="employer_type", native_enum=False),
        nullable=False,
        default="household",
    )
    location_id = db.Column(
        db.Integer, db.ForeignKey("locations.location_id"), nullable=False
    )
    address = db.Column(db.String(255), nullable=True)
    verification_status = db.Column(
        db.Enum("pending", "verified", "rejected", name="verification_status", native_enum=False),
        nullable=False,
        default="pending",
    )
    verification_note = db.Column(db.String(255), nullable=True)
    verified_by = db.Column(db.Integer, db.ForeignKey("admins.admin_id"), nullable=True)
    verified_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    user = db.relationship("User", back_populates="employer_profile")
    location = db.relationship("Location")
    verifier = db.relationship("Admin", foreign_keys=[verified_by])
    jobs = db.relationship("Job", back_populates="employer")

    @property
    def display_title(self) -> str:
        return self.org_name or self.contact_name

    @property
    def is_verified(self) -> bool:
        return self.verification_status == "verified"


class Admin(db.Model):
    __tablename__ = "admins"

    admin_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), unique=True, nullable=False
    )
    full_name = db.Column(db.String(100), nullable=False)

    user = db.relationship("User", back_populates="admin_profile")


class Job(db.Model):
    __tablename__ = "jobs"
    __table_args__ = (
        Index("idx_jobs_status_location", "status", "location_id"),
    )

    job_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    employer_id = db.Column(
        db.Integer, db.ForeignKey("employers.employer_id", ondelete="CASCADE"), nullable=False
    )
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    location_id = db.Column(
        db.Integer, db.ForeignKey("locations.location_id"), nullable=False
    )
    site_address = db.Column(db.String(255), nullable=True)
    daily_wage = db.Column(db.Numeric(8, 2), nullable=False)
    duration_days = db.Column(db.SmallInteger, nullable=False, default=1)
    start_date = db.Column(db.Date, nullable=True)
    workers_needed = db.Column(db.SmallInteger, nullable=False, default=1)
    workers_hired = db.Column(db.SmallInteger, nullable=False, default=0)
    status = db.Column(
        db.Enum(
            "pending_review", "open", "filled", "closed", "removed",
            name="job_status",
            native_enum=False,
        ),
        nullable=False,
        default="pending_review",
    )
    is_flagged = db.Column(db.Boolean, nullable=False, default=False)
    flag_reason = db.Column(db.String(255), nullable=True)
    removal_reason = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    expires_at = db.Column(db.Date, nullable=True)

    employer = db.relationship("Employer", back_populates="jobs")
    location = db.relationship("Location")
    skill_links = db.relationship(
        "JobSkill", back_populates="job", cascade="all, delete-orphan"
    )
    applications = db.relationship(
        "Application", back_populates="job", cascade="all, delete-orphan"
    )

    @property
    def skill_ids(self) -> set[int]:
        return {link.skill_id for link in self.skill_links}

    @property
    def skills(self) -> list[Skill]:
        return [link.skill for link in self.skill_links if link.skill]

    @property
    def vacancies_left(self) -> int:
        return max(0, int(self.workers_needed) - int(self.workers_hired))

    @property
    def is_expired(self) -> bool:
        return self.expires_at is not None and self.expires_at < date.today()

    @property
    def is_open_for_applications(self) -> bool:
        return (
            self.status == "open"
            and self.vacancies_left > 0
            and not self.is_expired
            and self.employer is not None
            and self.employer.user is not None
            and self.employer.user.is_active
        )


class Application(db.Model):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("job_id", "worker_id", name="uq_application_job_worker"),
        Index("idx_applications_worker", "worker_id"),
        Index("idx_applications_job", "job_id"),
    )

    application_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    job_id = db.Column(
        db.Integer, db.ForeignKey("jobs.job_id", ondelete="CASCADE"), nullable=False
    )
    worker_id = db.Column(
        db.Integer, db.ForeignKey("workers.worker_id", ondelete="CASCADE"), nullable=False
    )
    initiated_by = db.Column(
        db.Enum("worker", "employer", name="application_initiator", native_enum=False),
        nullable=False,
    )
    status = db.Column(
        db.Enum(
            "pending", "accepted", "rejected", "withdrawn",
            name="application_status",
            native_enum=False,
        ),
        nullable=False,
        default="pending",
    )
    match_score = db.Column(db.Numeric(5, 2), nullable=True)
    message = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    decided_at = db.Column(db.DateTime, nullable=True)

    job = db.relationship("Job", back_populates="applications")
    worker = db.relationship("Worker", back_populates="applications")
    reviews = db.relationship("Review", back_populates="application", cascade="all, delete-orphan")


class Review(db.Model):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("application_id", "reviewer_user_id", name="uq_review_app_reviewer"),
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_review_rating_range"),
    )

    review_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    application_id = db.Column(
        db.Integer, db.ForeignKey("applications.application_id", ondelete="CASCADE"), nullable=False
    )
    reviewer_user_id = db.Column(
        db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    reviewee_user_id = db.Column(
        db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    rating = db.Column(db.SmallInteger, nullable=False)
    comment = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    application = db.relationship("Application", back_populates="reviews")
    reviewer = db.relationship("User", foreign_keys=[reviewer_user_id])
    reviewee = db.relationship("User", foreign_keys=[reviewee_user_id])


class Report(db.Model):
    __tablename__ = "reports"

    report_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    reporter_user_id = db.Column(
        db.Integer, db.ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    target_user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=True)
    target_job_id = db.Column(db.Integer, db.ForeignKey("jobs.job_id"), nullable=True)
    reason = db.Column(
        db.Enum(
            "fake_job", "asked_for_money", "harassment", "wrong_information", "other",
            name="report_reason",
            native_enum=False,
        ),
        nullable=False,
    )
    details = db.Column(db.String(500), nullable=True)
    status = db.Column(
        db.Enum(
            "open", "under_review", "resolved", "dismissed",
            name="report_status",
            native_enum=False,
        ),
        nullable=False,
        default="open",
    )
    admin_note = db.Column(db.String(500), nullable=True)
    handled_by = db.Column(db.Integer, db.ForeignKey("admins.admin_id"), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    resolved_at = db.Column(db.DateTime, nullable=True)

    reporter = db.relationship("User", foreign_keys=[reporter_user_id])
    target_user = db.relationship("User", foreign_keys=[target_user_id])
    target_job = db.relationship("Job", foreign_keys=[target_job_id])
    handler = db.relationship("Admin", foreign_keys=[handled_by])


class ActivityLog(db.Model):
    __tablename__ = "activity_log"

    log_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=True)
    action = db.Column(db.String(60), nullable=False, index=True)
    details = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    user = db.relationship("User", foreign_keys=[user_id])
