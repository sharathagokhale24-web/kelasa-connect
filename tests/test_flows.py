from datetime import date, timedelta
from app.extensions import db
from app.models import Application, Job, User
from app.services.security import accept_application_atomically
from tests.conftest import login


def test_T5_last_vacancy_cannot_overfill(app, base_data):
    job = base_data["job"]
    w1, w2 = base_data["w1"], base_data["w2"]
    assert job.workers_needed == 1

    a1 = Application(job_id=job.job_id, worker_id=w1.worker_id, initiated_by="worker", status="pending")
    a2 = Application(job_id=job.job_id, worker_id=w2.worker_id, initiated_by="worker", status="pending")
    db.session.add_all([a1, a2])
    db.session.commit()

    ok1, _ = accept_application_atomically(a1)
    ok2, msg2 = accept_application_atomically(a2)

    db.session.refresh(job)
    assert ok1 is True
    assert ok2 is False
    assert "no longer" in msg2.lower()
    assert job.workers_hired == 1
    assert job.status == "filled"


def test_T6_duplicate_application_blocked_and_withdraw_reapply_works(client, app, base_data):
    job = base_data["job"]
    login(client, "9845011101", "Worker@123")

    r1 = client.post(f"/worker/jobs/{job.job_id}/apply", data={"message": "First"}, follow_redirects=True)
    assert r1.status_code == 200
    assert Application.query.filter_by(job_id=job.job_id).count() == 1

    # Second apply must not create duplicate
    r2 = client.post(f"/worker/jobs/{job.job_id}/apply", data={"message": "Second"}, follow_redirects=True)
    assert b"already have" in r2.data
    assert Application.query.filter_by(job_id=job.job_id).count() == 1

    # Withdraw and re-apply gracefully reopens same row
    app_row = Application.query.filter_by(job_id=job.job_id).first()
    client.post(f"/worker/applications/{app_row.application_id}/withdraw", follow_redirects=True)
    r3 = client.post(f"/worker/jobs/{job.job_id}/apply", data={"message": "Reapply"}, follow_redirects=True)
    assert b"sent again" in r3.data
    assert Application.query.filter_by(job_id=job.job_id).count() == 1
    db.session.refresh(app_row)
    assert app_row.status == "pending"


def test_unverified_employer_job_held_and_capped(client, app, base_data):
    login(client, "9900022202", "Employer@123")
    painter_id = base_data["painter"].skill_id
    loc_id = base_data["hebbal"].location_id

    for idx in (1, 2):
        client.post(
            "/employer/jobs/new",
            data={
                "title": f"Pending Job {idx}",
                "skill_ids": [str(painter_id)],
                "location_id": str(loc_id),
                "daily_wage": "600",
                "duration_days": "2",
                "workers_needed": "1",
                "start_date": date.today().isoformat(),
            },
            follow_redirects=True,
        )

    assert Job.query.filter_by(employer_id=base_data["e2"].employer_id, status="pending_review").count() == 2

    # 3rd job must be blocked by unverified cap
    r3 = client.get("/employer/jobs/new", follow_redirects=True)
    assert b"at most 2 active jobs" in r3.data


def test_availability_toggle_and_language_switch(client, app, base_data):
    login(client, "9845011101", "Worker@123")
    resp = client.post("/worker/availability", json={"status": "busy"})
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "busy"

    # Language switch to Kannada
    r_kn = client.get("/lang/kn?next=/", follow_redirects=True)
    assert "ಕೆಲಸ ಕನೆಕ್ಟ್".encode("utf-8") in r_kn.data


def test_suspicious_wage_flagged_even_for_verified_employer(client, app, base_data):
    login(client, "9900022201", "Employer@123")
    client.post(
        "/employer/jobs/new",
        data={
            "title": "Suspicious Wage Job",
            "skill_ids": [str(base_data["painter"].skill_id)],
            "location_id": str(base_data["hebbal"].location_id),
            "daily_wage": "9000",
            "duration_days": "1",
            "workers_needed": "1",
            "start_date": date.today().isoformat(),
        },
        follow_redirects=True,
    )
    flagged = Job.query.filter_by(title="Suspicious Wage Job").first()
    assert flagged is not None
    assert flagged.status == "pending_review"
    assert flagged.is_flagged is True


def test_account_deletion_anonymizes_user(client, app, base_data):
    login(client, "9845011103", "Worker@123")
    uid = base_data["w3"].user_id
    r = client.post("/account/delete", follow_redirects=True)
    assert r.status_code == 200
    u = db.session.get(User, uid)
    assert u.is_deleted is True
    assert u.is_active_account is False
    assert u.worker_profile.full_name == "Deleted Worker"
