from app.extensions import db
from app.models import Application, Job
from app.services.security import reset_rate_limiter
from tests.conftest import login


def test_T4_contact_phone_and_site_address_hidden_until_accepted(client, app, base_data):
    job = base_data["job"]
    w1 = base_data["w1"]

    # Worker views job before applying -> employer phone & secret address must NOT appear in HTML
    login(client, "9845011101", "Worker@123")
    r_before = client.get(f"/jobs/{job.job_id}")
    assert b"9900022201" not in r_before.data
    assert b"Secret Site 42" not in r_before.data

    # Worker applies -> still hidden for BOTH sides
    client.post(f"/worker/jobs/{job.job_id}/apply", follow_redirects=True)
    r_pending = client.get(f"/jobs/{job.job_id}")
    assert b"9900022201" not in r_pending.data
    assert b"Secret Site 42" not in r_pending.data

    # Employer views pending applicant -> worker phone must NOT appear in HTML
    client.get("/logout")
    login(client, "9900022201", "Employer@123")
    r_emp_pending = client.get(f"/employer/jobs/{job.job_id}")
    assert b"9845011101" not in r_emp_pending.data

    # Employer accepts -> worker phone IS now visible
    app_row = Application.query.filter_by(job_id=job.job_id, worker_id=w1.worker_id).first()
    r_emp_acc = client.post(f"/employer/applications/{app_row.application_id}/accept", follow_redirects=True)
    assert b"9845011101" in r_emp_acc.data

    # Worker now sees employer phone & exact site address
    client.get("/logout")
    login(client, "9845011101", "Worker@123")
    r_after = client.get(f"/jobs/{job.job_id}")
    assert b"9900022201" in r_after.data
    assert b"Secret Site 42" in r_after.data


def test_T7_worker_cannot_access_admin_or_other_employer_job(client, app, base_data):
    login(client, "9845011101", "Worker@123")
    r_admin = client.get("/admin/")
    assert r_admin.status_code == 403

    client.get("/logout")
    login(client, "9900022202", "Employer@123")
    r_other = client.get(f"/employer/jobs/{base_data['job'].job_id}")
    assert r_other.status_code == 403


def test_T8_xss_escaped_in_job_title(client, app, base_data):
    job = base_data["job"]
    job.title = "<script>alert(1)</script>"
    db.session.commit()

    r = client.get(f"/jobs/{job.job_id}")
    assert r.status_code == 200
    assert b"<script>alert(1)</script>" not in r.data
    assert b"&lt;script&gt;alert(1)&lt;/script&gt;" in r.data


def test_login_rate_limiting(client, app, base_data):
    reset_rate_limiter()
    for _ in range(5):
        r = client.post("/login", data={"phone": "9845011101", "password": "wrongpassword"})
        assert r.status_code == 401

    r_blocked = client.post("/login", data={"phone": "9845011101", "password": "wrongpassword"})
    assert r_blocked.status_code == 429


def test_three_distinct_reports_auto_hide_job(client, app, base_data):
    job = base_data["job"]
    for phone in ("9845011101", "9845011102", "9845011103"):
        client.get("/logout")
        login(client, phone, "Worker@123")
        client.post(f"/worker/jobs/{job.job_id}/report", data={"reason": "asked_for_money"}, follow_redirects=True)

    db.session.refresh(job)
    assert job.status == "pending_review"
    assert job.is_flagged is True
