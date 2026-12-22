import os
from flask import Flask, render_template, request
from flask_login import current_user
from flask_wtf.csrf import CSRFError
from sqlalchemy import event
from sqlalchemy.engine import Engine
from config import Config
from app.extensions import csrf, db, login_manager
from app.i18n import current_language, t
from app.models import Application, Employer, Job, Report, User

FRONTEND_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "frontend")
)


@event.listens_for(Engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):
    """Ensure SQLite enforces foreign key constraints just like MySQL."""
    if dbapi_connection.__class__.__module__.startswith("sqlite3"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_app(config_class=Config) -> Flask:
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder=os.path.join(FRONTEND_DIR, "templates"),
        static_folder=os.path.join(FRONTEND_DIR, "static"),
    )
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    @login_manager.user_loader
    def load_user(user_id: str):
        try:
            uid = int(user_id)
        except (TypeError, ValueError):
            return None
        user = db.session.get(User, uid)
        if not user or user.is_deleted or not user.is_active_account:
            return None
        return user

    # Register blueprints
    from app.blueprints.main import main_bp
    from app.blueprints.auth import auth_bp
    from app.blueprints.worker import worker_bp
    from app.blueprints.employer import employer_bp
    from app.blueprints.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(worker_bp)
    app.register_blueprint(employer_bp)
    app.register_blueprint(admin_bp)

    # Security response headers
    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # Template globals & helpers
    @app.context_processor
    def inject_globals():
        lang = current_language()
        badges = {"worker_invites": 0, "employer_apps": 0, "admin_pending": 0}
        if current_user and current_user.is_authenticated:
            if current_user.role == "worker" and current_user.worker_profile:
                badges["worker_invites"] = Application.query.filter_by(
                    worker_id=current_user.worker_profile.worker_id,
                    initiated_by="employer",
                    status="pending",
                ).count()
            elif current_user.role == "employer" and current_user.employer_profile:
                badges["employer_apps"] = (
                    db.session.query(Application)
                    .join(Job, Application.job_id == Job.job_id)
                    .filter(
                        Job.employer_id == current_user.employer_profile.employer_id,
                        Application.initiated_by == "worker",
                        Application.status == "pending",
                    )
                    .count()
                )
            elif current_user.role == "admin":
                badges["admin_pending"] = (
                    Employer.query.filter_by(verification_status="pending").count()
                    + Job.query.filter_by(status="pending_review").count()
                    + Report.query.filter(Report.status.in_(("open", "under_review"))).count()
                )
        return {
            "t": t,
            "lang": lang,
            "nav_badges": badges,
            "current_path": request.full_path if request.query_string else request.path,
        }

    # Friendly error pages
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(429)
    def too_many_requests(error):
        return render_template("errors/429.html"), 429

    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        return render_template("errors/403.html", csrf_message=True), 400

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    # Auto-create tables cleanly on first run and seed reference skills/localities
    # so registration dropdowns are never empty even without running seed_data.py.
    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            from app.seed_defaults import ensure_reference_data
            ensure_reference_data()

    return app
