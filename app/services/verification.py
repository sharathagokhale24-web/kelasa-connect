import re
from datetime import timedelta
from flask import current_app
from app.extensions import db
from app.models import Employer, Job, User, utcnow
from app.services.security import log_activity

SCAM_KEYWORDS = (
    "registration fee",
    "advance fee",
    "security deposit",
    "processing fee",
    "pay first",
    "pay deposit",
    "upi transfer",
    "transfer money",
    "send money",
    "deposit rs",
    "fee required",
    "joining fee",
    "ಮುಂಗಡ ಹಣ",
    "ಹಣ ಕಟ್ಟಿ",
)

PHONE_IN_TEXT_RE = re.compile(r"(?<!\d)[6-9]\d{9}(?!\d)")
URL_IN_TEXT_RE = re.compile(r"(https?://|www\.|bit\.ly/|t\.me/|wa\.me/)", re.IGNORECASE)
HAS_LETTER_RE = re.compile(r"[A-Za-z\u0C80-\u0CFF]")


def _contains_scam_phrase(text: str) -> str | None:
    lowered = (text or "").lower()
    for phrase in SCAM_KEYWORDS:
        if phrase in lowered:
            return phrase
    return None


def auto_verify_employer(employer: Employer, user: User) -> tuple[bool, str]:
    """Automatically verify clean employers; hold only suspicious exceptions for admin review.

    Returns (verified: bool, reason_note: str).
    """
    reasons: list[str] = []

    if not user.is_active_account or user.is_deleted:
        reasons.append("Account is inactive.")
    if not user.consent_given_at:
        reasons.append("Consent timestamp missing.")
    if not employer.contact_name or len(employer.contact_name.strip()) < 2 or not HAS_LETTER_RE.search(employer.contact_name):
        reasons.append("Contact name looks incomplete or invalid.")
    if not employer.location_id:
        reasons.append("No primary locality selected.")

    # Business / contractor accounts should provide an org name or address.
    if employer.employer_type in ("business", "contractor"):
        if not (employer.org_name and len(employer.org_name.strip()) >= 2) and not (
            employer.address and len(employer.address.strip()) >= 5
        ):
            reasons.append("Business/contractor missing both organisation name and address.")

    # Flag if matching a previously rejected or suspended employer's org name.
    if employer.org_name and employer.org_name.strip():
        bad_match = (
            db.session.query(Employer)
            .join(User, Employer.user_id == User.user_id)
            .filter(
                Employer.employer_id != employer.employer_id,
                db.func.lower(Employer.org_name) == employer.org_name.strip().lower(),
                (Employer.verification_status == "rejected") | (User.is_active_account.is_(False)),
            )
            .first()
        )
        if bad_match:
            reasons.append("Organisation name matches a previously rejected or suspended account.")

    scam_hit = _contains_scam_phrase(f"{employer.contact_name} {employer.org_name or ''} {employer.address or ''}")
    if scam_hit:
        reasons.append(f"Suspicious phrase detected: '{scam_hit}'.")

    if reasons:
        note = "Held for admin review: " + " ".join(reasons)
        employer.verification_status = "pending"
        employer.verification_note = note[:255]
        log_activity("employer_auto_flagged", f"Employer #{employer.employer_id} held: {note}", user_id=user.user_id)
        return False, note

    note = "Auto-verified (passed automated trust checks)."
    employer.verification_status = "verified"
    employer.verification_note = note
    employer.verified_at = utcnow()
    log_activity("employer_auto_verified", f"Employer #{employer.employer_id} auto-verified on registration.", user_id=user.user_id)
    return True, note


def auto_screen_job(job: Job, employer: Employer) -> tuple[bool, bool, str | None]:
    """Screen a job post automatically before publishing.

    Returns (approved: bool, is_flagged: bool, flag_reason: str | None).
    Clean jobs go live instantly; only flagged exceptions wait for admin review.
    """
    reasons: list[str] = []

    low = current_app.config.get("SUSPICIOUS_LOW_WAGE", 200)
    high = current_app.config.get("SUSPICIOUS_HIGH_WAGE", 5000)
    max_auto_workers = current_app.config.get("AUTO_APPROVE_MAX_WORKERS", 50)
    daily_wage = float(job.daily_wage or 0)

    if daily_wage < low:
        reasons.append(f"Daily wage (₹{daily_wage:.0f}) is unusually low.")
    elif daily_wage > high:
        reasons.append(f"Daily wage (₹{daily_wage:.0f}) is unusually high.")

    if int(job.workers_needed or 0) > max_auto_workers:
        reasons.append(f"Large headcount ({job.workers_needed} workers) needs quick review.")

    combined_text = f"{job.title or ''} {job.description or ''}"
    scam_hit = _contains_scam_phrase(combined_text)
    if scam_hit:
        reasons.append(f"Possible scam/fee phrase detected: '{scam_hit}'.")

    if PHONE_IN_TEXT_RE.search(combined_text):
        reasons.append("Phone number found in job text (contacts must stay masked until accepted).")

    if URL_IN_TEXT_RE.search(combined_text):
        reasons.append("External link found in job text.")

    # Duplicate-spam guard within last 24 hours (skip self when editing).
    recent_cutoff = utcnow() - timedelta(hours=24)
    dup_query = Job.query.filter(
        Job.employer_id == employer.employer_id,
        db.func.lower(Job.title) == (job.title or "").strip().lower(),
        Job.location_id == job.location_id,
        Job.daily_wage == job.daily_wage,
        Job.created_at >= recent_cutoff,
    )
    if job.job_id:
        dup_query = dup_query.filter(Job.job_id != job.job_id)
    if dup_query.first():
        reasons.append("Duplicate job posted in the last 24 hours.")

    if reasons:
        return False, True, " ".join(reasons)[:255]

    if not employer.is_verified:
        return False, False, "Employer account is waiting for review."

    return True, False, None
