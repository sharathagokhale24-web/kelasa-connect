from datetime import date
from app.extensions import db
from app.models import Employer, Job, Location
from tests.conftest import login


def test_worker_register_with_existing_and_custom_locality(client, app, base_data):
    # Custom "other" locality creates Location automatically
    r = client.post(
        "/register/worker",
        data={
            "phone": "9811100001",
            "password": "Password123",
            "full_name": "Arun Gowda",
            "location_id": "other",
            "custom_area": "Kanakapura Road",
            "custom_district": "Bengaluru",
            "max_travel_km": "15",
            "skill_ids": [str(base_data["painter"].skill_id)],
            f"exp_{base_data['painter'].skill_id}": "3",
            "expected_daily_wage": "750",
            "availability_status": "available",
            "consent": "on",
        },
        follow_redirects=True,
    )
    assert r.status_code == 200
    assert b"Account created" in r.data
    new_loc = Location.query.filter_by(area_name="Kanakapura Road").first()
    assert new_loc is not None


def test_login_accepts_plus_91_with_spaces(client, app, base_data):
    r = client.post(
        "/login",
        data={"phone": "+91 98450 11101", "password": "Worker@123"},
        follow_redirects=True,
    )
    assert r.status_code == 200
    assert b"Welcome back" in r.data


def test_employer_auto_verified_when_clean(client, app, base_data):
    r = client.post(
        "/register/employer",
        data={
            "phone": "9911100001",
            "password": "Password123",
            "contact_name": "Ramesh Rao",
            "employer_type": "business",
            "org_name": "Rao Hardware",
            "location_id": str(base_data["hebbal"].location_id),
            "address": "Main Road, Hebbal",
            "consent": "on",
        },
        follow_redirects=True,
    )
    assert r.status_code == 200
    assert b"automatically verified" in r.data
    emp = Employer.query.filter_by(org_name="Rao Hardware").first()
    assert emp.verification_status == "verified"

    # Clean job posted by auto-verified employer goes live immediately
    rj = client.post(
        "/employer/jobs/new",
        data={
            "title": "Store Painting Work",
            "description": "Repaint interior shelves and front shutter.",
            "skill_ids": [str(base_data["painter"].skill_id)],
            "location_id": str(base_data["hebbal"].location_id),
            "daily_wage": "750",
            "duration_days": "2",
            "workers_needed": "2",
            "start_date": date.today().isoformat(),
        },
        follow_redirects=True,
    )
    assert rj.status_code == 200
    job = Job.query.filter_by(title="Store Painting Work").first()
    assert job.status == "open"
    assert job.is_flagged is False


def test_employer_held_for_review_when_incomplete_business(client, app, base_data):
    r = client.post(
        "/register/employer",
        data={
            "phone": "9911100002",
            "password": "Password123",
            "contact_name": "Unknown Contractor",
            "employer_type": "contractor",
            "org_name": "",
            "location_id": str(base_data["hebbal"].location_id),
            "address": "",
            "consent": "on",
        },
        follow_redirects=True,
    )
    assert r.status_code == 200
    emp = Employer.query.filter_by(contact_name="Unknown Contractor").first()
    assert emp.verification_status == "pending"


def test_job_auto_screen_catches_scam_phone_link_and_edit(client, app, base_data):
    login(client, "9900022201", "Employer@123")
    base_payload = {
        "skill_ids": [str(base_data["painter"].skill_id)],
        "location_id": str(base_data["hebbal"].location_id),
        "daily_wage": "750",
        "duration_days": "2",
        "workers_needed": "2",
        "start_date": date.today().isoformat(),
    }

    # Scam phrase
    client.post("/employer/jobs/new", data={**base_payload, "title": "Painter Needed", "description": "Pay registration fee first before joining."})
    assert Job.query.filter_by(description="Pay registration fee first before joining.").first().status == "pending_review"

    # Phone number embedded in text
    client.post("/employer/jobs/new", data={**base_payload, "title": "Quick Paint Job", "description": "Call me directly on 9845012345 today."})
    assert Job.query.filter_by(title="Quick Paint Job").first().status == "pending_review"

    # External URL
    client.post("/employer/jobs/new", data={**base_payload, "title": "Urgent Wall Work", "description": "Apply at https://scam.example.com"})
    assert Job.query.filter_by(title="Urgent Wall Work").first().status == "pending_review"

    # Clean post edited later into a scam gets re-flagged
    client.post("/employer/jobs/new", data={**base_payload, "title": "Clean Edit Test", "description": "Normal painting."})
    j = Job.query.filter_by(title="Clean Edit Test").first()
    assert j.status == "open"
    client.post(f"/employer/jobs/{j.job_id}/edit", data={**base_payload, "title": "Clean Edit Test", "description": "Send security deposit first."})
    db.session.refresh(j)
    assert j.status == "pending_review"
    assert j.is_flagged is True


def test_edit_job_preserves_selected_skills_on_error(client, app, base_data):
    login(client, "9900022201", "Employer@123")
    j = base_data["job"]
    r = client.post(
        f"/employer/jobs/{j.job_id}/edit",
        data={
            "title": "X",  # invalid (<3 chars)
            "skill_ids": [str(base_data["painter"].skill_id)],
            "location_id": str(base_data["hebbal"].location_id),
            "daily_wage": "750",
            "duration_days": "2",
            "workers_needed": "2",
        },
    )
    assert r.status_code == 400
    assert b"at least 3 characters" in r.data
    assert b"checked" in r.data


def test_admin_batch_auto_screen_pending(client, app, base_data):
    from app.models import utcnow
    # Give pending employer e2 valid org_name and consent so batch auto-screen verifies them
    e2 = base_data["e2"]
    e2.org_name = "Ganesh Traders"
    e2.user.consent_given_at = utcnow()
    db.session.commit()

    login(client, "9000000001", "Admin@12345")
    r = client.post("/admin/auto-screen", follow_redirects=True)
    assert r.status_code == 200
    db.session.refresh(e2)
    assert e2.verification_status == "verified"
