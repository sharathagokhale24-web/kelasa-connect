import os
import secrets
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))
load_dotenv(os.path.join(BASE_DIR, ".env"))

INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
os.makedirs(INSTANCE_DIR, exist_ok=True)


def _default_sqlite_uri() -> str:
    db_path = os.path.join(INSTANCE_DIR, "kelasa_connect.db")
    return f"sqlite:///{db_path}"


class Config:
    # Use SECRET_KEY from environment; fall back to a process-local random key
    # (in production, always set SECRET_KEY in .env so sessions survive restarts).
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or _default_sqlite_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # Security / Cookie settings
    IS_PRODUCTION = os.environ.get("FLASK_ENV") == "production"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = IS_PRODUCTION
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = IS_PRODUCTION
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    # CSRF Protection
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600 * 4  # 4 hours

    # Login rate limiting (failed attempts per window)
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_WINDOW_SECONDS = 60

    # Business rules & anti-scam thresholds
    UNVERIFIED_MAX_ACTIVE_JOBS = 2
    AUTO_HIDE_REPORT_THRESHOLD = 3
    MIN_DAILY_WAGE = 100
    MAX_DAILY_WAGE = 50000
    SUSPICIOUS_LOW_WAGE = 200
    SUSPICIOUS_HIGH_WAGE = 5000
    AUTO_APPROVE_MAX_WORKERS = 50
    DEFAULT_JOB_EXPIRY_DAYS = 30
    DEFAULT_MAX_TRAVEL_KM = 15
    MIN_PASSWORD_LENGTH = 8

    # Transparent rule-based matching weights (must sum to 100)
    MATCH_WEIGHT_SKILL = 40
    MATCH_WEIGHT_LOCATION = 30
    MATCH_WEIGHT_AVAILABILITY = 15
    MATCH_WEIGHT_WAGE = 15
    MATCH_FULL_DISTANCE_KM = 5
    MATCH_MIN_DISPLAY_SCORE = 40
    MATCH_EXCELLENT_THRESHOLD = 80
    MATCH_GOOD_THRESHOLD = 60

    # Pagination
    JOBS_PER_PAGE = 12


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test-secret-key-for-pytest-only"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False
    REMEMBER_COOKIE_SECURE = False
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_WINDOW_SECONDS = 60
