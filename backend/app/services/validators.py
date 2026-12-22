import re
from datetime import date
from decimal import Decimal, InvalidOperation

INDIAN_PHONE_RE = re.compile(r"^[6-9]\d{9}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def clean_phone(raw: str | None) -> str:
    """Strip spaces, hyphens, and +91 prefix to normalize a 10-digit Indian phone number."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits


def is_valid_phone(phone: str) -> bool:
    return bool(INDIAN_PHONE_RE.match(phone or ""))


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_RE.match(email or ""))


def validate_password(password: str, min_length: int = 8) -> tuple[bool, str | None]:
    if not password or len(password) < min_length:
        return False, f"Password must be at least {min_length} characters long."
    if len(password) > 128:
        return False, "Password is too long."
    return True, None


def parse_positive_int(raw: str | None, min_val: int, max_val: int) -> int | None:
    try:
        val = int(str(raw).strip())
    except (TypeError, ValueError):
        return None
    if val < min_val or val > max_val:
        return None
    return val


def parse_wage(raw: str | None, min_wage: float = 100, max_wage: float = 50000) -> Decimal | None:
    try:
        value = Decimal(str(raw).strip())
    except (InvalidOperation, TypeError, ValueError):
        return None
    if value.is_nan() or value.is_infinite():
        return None
    if value < Decimal(str(min_wage)) or value > Decimal(str(max_wage)):
        return None
    return value.quantize(Decimal("0.01"))


def parse_iso_date(raw: str | None) -> date | None:
    if not raw or not str(raw).strip():
        return None
    try:
        return date.fromisoformat(str(raw).strip())
    except ValueError:
        return None


def clean_text(raw: str | None, max_len: int) -> str:
    text = (raw or "").strip()
    return text[:max_len]
