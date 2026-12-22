"""Idempotent seed script for Kelasa Connect.

Run from the project root:
    python scripts/seed_data.py
"""
import os
import sys
from datetime import date, timedelta

# Allow importing `app` when executed directly from project root or scripts/.
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app import create_app
from app.extensions import db
from app.models import (
    ActivityLog,
    Admin,
    Application,
    Employer,
    Job,
    JobSkill,
    Location,
    Report,
    Review,
    Skill,
    User,
    Worker,
    WorkerSkill,
    utcnow,
)

SKILLS = [
    ("Plumber", "ಪ್ಲಂಬರ್", "plumber", 650, 1100),
    ("Electrician", "ಎಲೆಕ್ಟ್ರಿಷಿಯನ್", "electrician", 700, 1200),
    ("Painter", "ಪೇಂಟರ್", "painter", 600, 1000),
    ("Carpenter", "ಬಡಗಿ", "carpenter", 700, 1200),
    ("Mason", "ಗಾರೆ ಕೆಲಸಗಾರ", "mason", 650, 1100),
    ("Cleaner", "ಸ್ವಚ್ಛತಾ ಕೆಲಸಗಾರ", "cleaner", 400, 700),
    ("Driver", "ಚಾಲಕ", "driver", 600, 1100),
    ("Gardener", "ತೋಟಗಾರ", "gardener", 450, 800),
    ("Helper / Labourer", "ಸಹಾಯಕ / ಕೂಲಿ", "helper", 450, 750),
    ("Welder", "ವೆಲ್ಡರ್", "welder", 700, 1250),
    ("Tiles Worker", "ಟೈಲ್ಸ್ ಕೆಲಸಗಾರ", "tiles", 700, 1200),
    ("AC / Appliance Tech", "ಎಸಿ ತಂತ್ರಜ್ಞ", "appliance", 750, 1400),
]

# 35 Karnataka localities with approximate real lat/long coordinates
LOCATIONS = [
    ("Hebbal", "ಹೆಬ್ಬಾಳ", "Bengaluru North", "Bengaluru", 13.0358, 77.5970),
    ("Yelahanka", "ಯಲಹಂಕ", "Bengaluru North", "Bengaluru", 13.1007, 77.5963),
    ("Jakkur", "ಜಕ್ಕೂರು", "Bengaluru North", "Bengaluru", 13.0772, 77.6062),
    ("RT Nagar", "ಆರ್‌ಟಿ ನಗರ", "Bengaluru North", "Bengaluru", 13.0213, 77.5970),
    ("Mathikere", "ಮತ್ತೀಕೆರೆ", "Bengaluru North", "Bengaluru", 13.0324, 77.5579),
    ("Yeshwanthpur", "ಯಶವಂತಪುರ", "Bengaluru North", "Bengaluru", 13.0285, 77.5406),
    ("Malleshwaram", "ಮಲ್ಲೇಶ್ವರಂ", "Bengaluru North", "Bengaluru", 13.0031, 77.5643),
    ("Rajajinagar", "ರಾಜಾಜಿನಗರ", "Bengaluru West", "Bengaluru", 12.9982, 77.5530),
    ("Peenya", "ಪೀಣ್ಯ", "Bengaluru North", "Bengaluru", 13.0329, 77.5273),
    ("Indiranagar", "ಇಂದಿರಾನಗರ", "Bengaluru East", "Bengaluru", 12.9784, 77.6408),
    ("KR Puram", "ಕೆಆರ್ ಪುರಂ", "Bengaluru East", "Bengaluru", 13.0075, 77.6959),
    ("Whitefield", "ವೈಟ್‌ಫೀಲ್ಡ್", "Bengaluru East", "Bengaluru", 12.9698, 77.7500),
    ("Marathahalli", "ಮಾರತ್ತಹಳ್ಳಿ", "Bengaluru East", "Bengaluru", 12.9591, 77.6974),
    ("Koramangala", "ಕೋರಮಂಗಲ", "Bengaluru South", "Bengaluru", 12.9352, 77.6245),
    ("Jayanagar", "ಜಯನಗರ", "Bengaluru South", "Bengaluru", 12.9250, 77.5938),
    ("BTM Layout", "ಬಿಟಿಎಂ ಲೇಔಟ್", "Bengaluru South", "Bengaluru", 12.9166, 77.6101),
    ("Electronic City", "ಎಲೆಕ್ಟ್ರಾನಿಕ್ ಸಿಟಿ", "Anekal", "Bengaluru", 12.8399, 77.6770),
    ("Kengeri", "ಕೆಂಗೇರಿ", "Bengaluru South", "Bengaluru", 12.9081, 77.4857),
    ("Banashankari", "ಬನಶಂಕರಿ", "Bengaluru South", "Bengaluru", 12.9255, 77.5468),
    ("HSR Layout", "ಎಚ್‌ಎಸ್‌ಆರ್ ಲೇಔಟ್", "Bengaluru South", "Bengaluru", 12.9121, 77.6446),
    ("Vijayanagar", "ವಿಜಯನಗರ", "Bengaluru West", "Bengaluru", 12.9719, 77.5302),
    ("Banaswadi", "ಬಾಣಸವಾಡಿ", "Bengaluru East", "Bengaluru", 13.0124, 77.6512),
    ("Kuvempunagar", "ಕುವೆಂಪುನಗರ", "Mysuru", "Mysuru", 12.2852, 76.6251),
    ("Vijayanagar Mysuru", "ವಿಜಯನಗರ ಮೈಸೂರು", "Mysuru", "Mysuru", 12.3324, 76.6119),
    ("Hebbal Mysuru", "ಹೆಬ್ಬಾಳ ಮೈಸೂರು", "Mysuru", "Mysuru", 12.3532, 76.6114),
    ("Nanjangud", "ನಂಜನಗೂಡು", "Nanjangud", "Mysuru", 12.1190, 76.6820),
    ("Kadri", "ಕದ್ರಿ", "Mangaluru", "Dakshina Kannada", 12.8886, 74.8558),
    ("Surathkal", "ಸುರತ್ಕಲ್", "Mangaluru", "Dakshina Kannada", 13.0108, 74.7943),
    ("Vidyanagar Hubballi", "ವಿದ್ಯಾನಗರ ಹುಬ್ಬಳ್ಳಿ", "Hubballi", "Dharwad", 15.3647, 75.1240),
    ("Gokul Road", "ಗೋಕುಲ್ ರಸ್ತೆ", "Hubballi", "Dharwad", 15.3522, 75.0955),
    ("Saptapur", "ಸಪ್ತಾಪುರ", "Dharwad", "Dharwad", 15.4589, 75.0078),
    ("Tilakwadi", "ತಿಲಕವಾಡಿ", "Belagavi", "Belagavi", 15.8390, 74.5041),
    ("Shivamogga Town", "ಶಿವಮೊಗ್ಗ ನಗರ", "Shivamogga", "Shivamogga", 13.9299, 75.5681),
    ("Tumakuru Town", "ತುಮಕೂರು ನಗರ", "Tumakuru", "Tumakuru", 13.3379, 77.1173),
    ("Devanahalli", "ದೇವನಹಳ್ಳಿ", "Devanahalli", "Bengaluru Rural", 13.2473, 77.7124),
]


def seed():
    app = create_app()
    with app.app_context():
        db.create_all()

        # 1. Seed skills
        skill_map = {}
        for name_en, name_kn, icon, lo, hi in SKILLS:
            s = Skill.query.filter_by(name_en=name_en).first()
            if not s:
                s = Skill(
                    name_en=name_en,
                    name_kn=name_kn,
                    icon=icon,
                    typical_min_wage=lo,
                    typical_max_wage=hi,
                    is_active=True,
                )
                db.session.add(s)
                db.session.flush()
            skill_map[name_en] = s

        # 2. Seed locations
        loc_map = {}
        for area, area_kn, taluk, district, lat, lng in LOCATIONS:
            loc = Location.query.filter_by(district=district, area_name=area).first()
            if not loc:
                loc = Location(
                    area_name=area,
                    area_name_kn=area_kn,
                    taluk=taluk,
                    district=district,
                    latitude=lat,
                    longitude=lng,
                )
                db.session.add(loc)
                db.session.flush()
            loc_map[area] = loc

        # 3. Seed Admin account
        admin_phone = os.environ.get("ADMIN_PHONE", "9000000001")
        admin_pw = os.environ.get("ADMIN_PASSWORD", "Admin@12345")
        admin_name = os.environ.get("ADMIN_NAME", "Kelasa Admin")
        admin_user = User.query.filter_by(phone=admin_phone).first()
        if not admin_user:
            admin_user = User(
                phone=admin_phone,
                email="admin@kelasa.local",
                role="admin",
                language="en",
                consent_given_at=utcnow(),
            )
            admin_user.set_password(admin_pw)
            db.session.add(admin_user)
            db.session.flush()
            admin_profile = Admin(user_id=admin_user.user_id, full_name=admin_name)
            db.session.add(admin_profile)
            db.session.flush()
        else:
            admin_profile = admin_user.admin_profile

        # Helper to avoid duplicate demo accounts
        def ensure_worker(phone, pw, name, area, travel_km, wage, avail, skill_list, lang="en", bio=None):
            u = User.query.filter_by(phone=phone).first()
            if u:
                return u.worker_profile
            u = User(phone=phone, role="worker", language=lang, consent_given_at=utcnow())
            u.set_password(pw)
            db.session.add(u)
            db.session.flush()
            w = Worker(
                user_id=u.user_id,
                full_name=name,
                location_id=loc_map[area].location_id,
                max_travel_km=travel_km,
                expected_daily_wage=wage,
                availability_status=avail,
                bio=bio,
                emergency_contact_name="Family Contact",
                emergency_contact_phone="9845000099",
            )
            db.session.add(w)
            db.session.flush()
            for sk_name, yrs in skill_list:
                db.session.add(WorkerSkill(worker_id=w.worker_id, skill_id=skill_map[sk_name].skill_id, years_experience=yrs))
            return w

        def ensure_employer(phone, pw, contact, org, emp_type, area, address, status="verified"):
            u = User.query.filter_by(phone=phone).first()
            if u:
                return u.employer_profile
            u = User(phone=phone, role="employer", language="en", consent_given_at=utcnow())
            u.set_password(pw)
            db.session.add(u)
            db.session.flush()
            e = Employer(
                user_id=u.user_id,
                contact_name=contact,
                org_name=org,
                employer_type=emp_type,
                location_id=loc_map[area].location_id,
                address=address,
                verification_status=status,
                verified_by=admin_profile.admin_id if status == "verified" else None,
                verified_at=utcnow() if status == "verified" else None,
            )
            db.session.add(e)
            db.session.flush()
            return e

        # 4. Seed Demo Workers (password for all demo workers: Worker@123)
        ravi = ensure_worker("9845011101", "Worker@123", "Ravi Kumar", "Hebbal", 15, 700, "available", [("Painter", 4), ("Helper / Labourer", 2)], bio="Clean interior and exterior house painting.")
        lakshmi = ensure_worker("9845011102", "Worker@123", "Lakshmi Devi", "RT Nagar", 10, 500, "available", [("Cleaner", 5), ("Gardener", 2)], lang="kn", bio="Homes, offices, and terrace gardens.")
        mahesh = ensure_worker("9845011103", "Worker@123", "Mahesh Gowda", "Yelahanka", 20, 800, "available", [("Electrician", 6), ("AC / Appliance Tech", 3)], bio="House wiring, MCB panel, inverter setup.")
        shankar = ensure_worker("9845011104", "Worker@123", "Shankar Naik", "Malleshwaram", 15, 750, "busy", [("Plumber", 5), ("Tiles Worker", 2)], bio="Bathroom fitting and leak repair.")
        prakash = ensure_worker("9845011105", "Worker@123", "Prakash Shetty", "Jayanagar", 20, 850, "available", [("Carpenter", 8)], bio="Modular doors, cupboards, and repairs.")
        basavaraj = ensure_worker("9845011106", "Worker@123", "Basavaraj M", "KR Puram", 25, 750, "available", [("Mason", 7), ("Tiles Worker", 4)], bio="Brickwork, plastering, and flooring.")

        # 5. Seed Demo Employers (password for all demo employers: Employer@123)
        suresh = ensure_employer("9900022201", "Employer@123", "Suresh Rao", "Suresh Constructions", "contractor", "Hebbal", "No. 14, 2nd Cross, Hebbal Kempapura, Bengaluru", "verified")
        anitha = ensure_employer("9900022202", "Employer@123", "Anitha Nair", None, "household", "RT Nagar", "Flat 302, Green View Apartments, RT Nagar, Bengaluru", "verified")
        kiran = ensure_employer("9900022203", "Employer@123", "Kiran Patil", "Nandi Interiors & Build", "business", "Yelahanka", "Plot 8, New Town Main Road, Yelahanka, Bengaluru", "verified")
        manju = ensure_employer("9900022204", "Employer@123", "Manjunath H", "Sri Ganesh Traders", "business", "Peenya", "Shed 4, Peenya 2nd Stage, Bengaluru", "pending")

        # 6. Seed Demo Jobs (only if none exist yet so rerunning is safe)
        if Job.query.count() == 0:
            today = date.today()
            jobs_spec = [
                (suresh, "Interior House Painting (2BHK)", "Repaint living room, 2 bedrooms, and kitchen ceiling. Paint and brushes provided on site.", "Hebbal", "No. 22, 3rd Main, Hebbal Layout", 750, 5, today + timedelta(days=1), 2, 0, "open", ["Painter"]),
                (kiran, "Exterior Wall Painting & Primer", "Compound wall and balcony repainting for an independent house.", "Yelahanka", "Villa 7, Sector A, Yelahanka New Town", 680, 4, today + timedelta(days=2), 3, 1, "open", ["Painter", "Helper / Labourer"]),
                (kiran, "Full Flat Electrical Rewiring", "Replace switches, install LED lights, and wire 2 AC points.", "Jakkur", "4th Cross, Jakkur Plantation", 900, 3, today + timedelta(days=1), 2, 0, "open", ["Electrician"]),
                (anitha, "Deep Home Cleaning (3BHK)", "Festival cleaning: kitchen shelves, windows, bathrooms, and floors.", "RT Nagar", "Flat 302, Green View Apartments, RT Nagar", 550, 1, today, 2, 0, "open", ["Cleaner"]),
                (suresh, "Bathroom Plumbing & Tap Fitting", "Install wash basin, western commode, and check water line pressure.", "Mathikere", "No. 9, Pipeline Road, Mathikere", 820, 2, today + timedelta(days=3), 1, 0, "open", ["Plumber"]),
                (suresh, "Compound Wall Masonry Work", "Lay concrete blocks and plaster a 40-foot boundary wall.", "Hebbal", "Site 11, Bhadrappa Layout, Hebbal", 780, 6, today + timedelta(days=1), 4, 1, "open", ["Mason", "Helper / Labourer"]),
                (anitha, "Wardrobe Door Hinge & Lock Repair", "Fix two sagging wooden cupboard doors and replace bedroom door lock.", "Malleshwaram", "11th Cross, Malleshwaram", 900, 1, today + timedelta(days=2), 1, 0, "open", ["Carpenter"]),
                (kiran, "Kitchen Tiles Replacement", "Remove old cracked tiles and lay vitrified tiles (120 sq ft).", "Banaswadi", "No. 55, OMBR Layout, Banaswadi", 850, 3, today + timedelta(days=4), 2, 0, "open", ["Tiles Worker", "Mason"]),
                (suresh, "Urgent Painting - Distant Site", "Office painting work near Electronic City phase 1.", "Electronic City", "Tower B, Hosur Main Road", 700, 5, today + timedelta(days=2), 3, 0, "open", ["Painter"]),
                (manju, "Warehouse Loading & Cleaning", "Shift light cartons and sweep warehouse floor. Pending employer verification.", "Peenya", "Shed 4, Peenya 2nd Stage", 500, 2, today + timedelta(days=2), 2, 0, "pending_review", ["Helper / Labourer", "Cleaner"]),
            ]

            created_jobs = []
            for emp, title, desc, area, addr, wage, dur, start, needed, hired, status, sk_names in jobs_spec:
                j = Job(
                    employer_id=emp.employer_id,
                    title=title,
                    description=desc,
                    location_id=loc_map[area].location_id,
                    site_address=addr,
                    daily_wage=wage,
                    duration_days=dur,
                    start_date=start,
                    workers_needed=needed,
                    workers_hired=hired,
                    status=status,
                    expires_at=start + timedelta(days=30),
                )
                db.session.add(j)
                db.session.flush()
                for sn in sk_names:
                    db.session.add(JobSkill(job_id=j.job_id, skill_id=skill_map[sn].skill_id))
                created_jobs.append(j)

            # Seed one accepted application, one pending application, one employer invitation
            accepted_app = Application(
                job_id=created_jobs[5].job_id,
                worker_id=basavaraj.worker_id,
                initiated_by="worker",
                status="accepted",
                match_score=86.5,
                message="I have 7 years masonry experience and can bring basic tools.",
                decided_at=utcnow(),
            )
            pending_app = Application(
                job_id=created_jobs[3].job_id,
                worker_id=lakshmi.worker_id,
                initiated_by="worker",
                status="pending",
                match_score=96.0,
                message="Available today morning.",
            )
            invite_app = Application(
                job_id=created_jobs[1].job_id,
                worker_id=ravi.worker_id,
                initiated_by="employer",
                status="pending",
                match_score=74.2,
                message="We saw your painting profile. Would you like to join for 4 days?",
            )
            db.session.add_all([accepted_app, pending_app, invite_app])
            db.session.flush()

            # Seed sample rating & open report
            db.session.add(
                Review(
                    application_id=accepted_app.application_id,
                    reviewer_user_id=basavaraj.user_id,
                    reviewee_user_id=suresh.user_id,
                    rating=5,
                    comment="Paid on time every evening. Good site supervisor.",
                )
            )
            db.session.add(
                Report(
                    reporter_user_id=mahesh.user_id,
                    target_job_id=created_jobs[9].job_id,
                    target_user_id=manju.user_id,
                    reason="wrong_information",
                    details="Address on job listing was incomplete; please verify before publishing.",
                    status="open",
                )
            )
            db.session.add(
                ActivityLog(
                    user_id=admin_user.user_id,
                    action="seed_initialized",
                    details="Demo Karnataka localities, skills, workers, employers, and jobs seeded.",
                )
            )

        db.session.commit()
        print("Seed completed successfully!")
        print(f"  Skills:    {Skill.query.count()}")
        print(f"  Locations: {Location.query.count()}")
        print(f"  Users:     {User.query.count()}")
        print(f"  Jobs:      {Job.query.count()}")
        print("\nDemo login credentials:")
        print(f"  Admin:    {admin_phone} / {admin_pw}")
        print("  Worker:   9845011101 / Worker@123   (Ravi Kumar - Painter, Hebbal)")
        print("  Employer: 9900022201 / Employer@123 (Suresh Constructions - Verified)")
        print("  Employer: 9900022204 / Employer@123 (Sri Ganesh Traders - Pending)")


if __name__ == "__main__":
    seed()
