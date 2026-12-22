import os
import sys
from datetime import date, timedelta
import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from config import TestConfig
from app import create_app
from app.extensions import db as _db
from app.models import Admin, Employer, Job, JobSkill, Location, Skill, User, Worker, WorkerSkill
from app.services.security import reset_rate_limiter


@pytest.fixture
def app():
    application = create_app(TestConfig)
    reset_rate_limiter()
    with application.app_context():
        _db.create_all()
        yield application
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def base_data(app):
    """Create common skills, locations, admin, 2 workers, 2 employers, and 1 open job."""
    painter = Skill(name_en="Painter", name_kn="ಪೇಂಟರ್", icon="painter")
    electrician = Skill(name_en="Electrician", name_kn="ಎಲೆಕ್ಟ್ರಿಷಿಯನ್", icon="electrician")
    hebbal = Location(area_name="Hebbal", area_name_kn="ಹೆಬ್ಬಾಳ", taluk="Bengaluru North", district="Bengaluru", latitude=13.0358, longitude=77.5970)
    yelahanka = Location(area_name="Yelahanka", area_name_kn="ಯಲಹಂಕ", taluk="Bengaluru North", district="Bengaluru", latitude=13.1007, longitude=77.5963)
    ecity = Location(area_name="Electronic City", area_name_kn="ಎಲೆಕ್ಟ್ರಾನಿಕ್ ಸಿಟಿ", taluk="Anekal", district="Bengaluru", latitude=12.8399, longitude=77.6770)
    _db.session.add_all([painter, electrician, hebbal, yelahanka, ecity])
    _db.session.flush()

    admin_user = User(phone="9000000001", role="admin")
    admin_user.set_password("Admin@12345")
    _db.session.add(admin_user)
    _db.session.flush()
    admin = Admin(user_id=admin_user.user_id, full_name="Test Admin")
    _db.session.add(admin)

    w1_user = User(phone="9845011101", role="worker")
    w1_user.set_password("Worker@123")
    w2_user = User(phone="9845011102", role="worker")
    w2_user.set_password("Worker@123")
    w3_user = User(phone="9845011103", role="worker")
    w3_user.set_password("Worker@123")
    _db.session.add_all([w1_user, w2_user, w3_user])
    _db.session.flush()

    w1 = Worker(user_id=w1_user.user_id, full_name="Ravi", location_id=hebbal.location_id, max_travel_km=15, expected_daily_wage=700, availability_status="available")
    w2 = Worker(user_id=w2_user.user_id, full_name="Sita", location_id=hebbal.location_id, max_travel_km=15, expected_daily_wage=700, availability_status="available")
    w3 = Worker(user_id=w3_user.user_id, full_name="Kiran W", location_id=hebbal.location_id, max_travel_km=15, expected_daily_wage=700, availability_status="available")
    _db.session.add_all([w1, w2, w3])
    _db.session.flush()
    for w in (w1, w2, w3):
        _db.session.add(WorkerSkill(worker_id=w.worker_id, skill_id=painter.skill_id, years_experience=3))

    e1_user = User(phone="9900022201", role="employer")
    e1_user.set_password("Employer@123")
    e2_user = User(phone="9900022202", role="employer")
    e2_user.set_password("Employer@123")
    _db.session.add_all([e1_user, e2_user])
    _db.session.flush()

    e1 = Employer(user_id=e1_user.user_id, contact_name="Suresh", org_name="Suresh Builders", employer_type="contractor", location_id=hebbal.location_id, address="Secret Site 42", verification_status="verified")
    e2 = Employer(user_id=e2_user.user_id, contact_name="Manju", employer_type="business", location_id=yelahanka.location_id, address="Hidden Shed 9", verification_status="pending")
    _db.session.add_all([e1, e2])
    _db.session.flush()

    job = Job(
        employer_id=e1.employer_id,
        title="House Painting",
        description="Interior walls",
        location_id=hebbal.location_id,
        site_address="Secret Site 42, Hebbal",
        daily_wage=750,
        duration_days=3,
        start_date=date.today() + timedelta(days=1),
        workers_needed=1,
        workers_hired=0,
        status="open",
        expires_at=date.today() + timedelta(days=20),
    )
    _db.session.add(job)
    _db.session.flush()
    _db.session.add(JobSkill(job_id=job.job_id, skill_id=painter.skill_id))
    _db.session.commit()

    return {
        "painter": painter,
        "electrician": electrician,
        "hebbal": hebbal,
        "yelahanka": yelahanka,
        "ecity": ecity,
        "admin": admin,
        "w1": w1,
        "w2": w2,
        "w3": w3,
        "e1": e1,
        "e2": e2,
        "job": job,
    }


def login(client, phone, password):
    return client.post("/login", data={"phone": phone, "password": password}, follow_redirects=True)
