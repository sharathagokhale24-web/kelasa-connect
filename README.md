# Kelasa Connect (ಕೆಲಸ ಕನೆಕ್ಟ್)

**Kelasa Connect** is a mobile-first local job and skill matching web portal for daily-wage and skilled workers across Karnataka, available in **Kannada and English**.

## Project Idea

Finding daily-wage work often depends on personal networks or middlemen, leaving workers unaware of fair pay and nearby openings. Kelasa Connect puts local jobs in one searchable platform with:

- **Direct wage transparency** — every job displays its daily wage upfront.
- **Simple, tap-first UI** — large buttons, skill icon tiles, dropdowns, and full Kannada/English support for low-friction mobile use.
- **Transparent 0–100 matching** — ranks jobs for workers and workers for employers using Skill (40%), Distance via Haversine formula (30%), Availability (15%), and Wage fit (15%).
- **Two-way hiring** — workers can apply or withdraw; employers can invite workers; both sides can accept or decline.
- **Contact privacy** — phone numbers and exact site addresses stay hidden on the server until both sides accept.
- **Automatic verification & trust** — clean employers and jobs are automatically verified and published using rule-based safety checks; only flagged exceptions (scam phrases, extreme wages, embedded phone numbers/links, duplicate spam, or 3+ user reports) go to the admin review queue. Also includes login rate limiting, CSRF protection, and mutual 1–5 star ratings.

## Tech Stack

- **Frontend:** Jinja2 HTML templates, Vanilla CSS (mobile-first), Vanilla JavaScript
- **Backend:** Python, Flask, Flask-Login, Flask-WTF (CSRF), Werkzeug
- **Database:** SQLAlchemy ORM (SQLite by default, MySQL-compatible via `DATABASE_URL`)
- **Localization:** JSON dictionaries (`en.json`, `kn.json`)
- **Testing:** pytest

## Project Structure

```text
kelasa-connect/
├── run.py                      # Application entry point
├── config.py                   # App settings, matching weights, security limits
├── requirements.txt            # Python dependencies
├── .env.example                # Environment variable template
├── .gitignore
├── scripts/
│   └── seed_data.py            # Seeds skills, Karnataka localities, and sample data
├── docs/
│   └── mysql_schema.sql        # MySQL 8 database schema
├── tests/                      # Automated pytest suite
│   ├── conftest.py
│   ├── test_matching.py
│   ├── test_flows.py
│   └── test_security.py
└── app/
    ├── __init__.py             # Flask app factory
    ├── extensions.py           # SQLAlchemy, LoginManager, CSRFProtect
    ├── models.py               # Database models (13 tables)
    ├── seed_defaults.py        # Default skills & Karnataka localities (auto-loaded)
    ├── i18n.py                 # Language loader (en/kn with fallback)
    ├── translations/           # en.json, kn.json
    ├── services/               # Backend services
    │   ├── location.py         # Haversine distance & bounding-box filter
    │   ├── matching.py         # 0–100 rule-based matching engine
    │   ├── verification.py     # Automatic employer verification & job screening
    │   ├── validators.py       # Server-side input validation
    │   └── security.py         # RBAC, rate limiter, contact gate, atomic accept
    ├── blueprints/             # Backend routes
    │   ├── main.py             # Home, language switch, browse/filter jobs, job detail
    │   ├── auth.py             # Login, logout, worker/employer registration, deletion
    │   ├── worker.py           # Dashboard, matches, apply/withdraw, invites, profile
    │   ├── employer.py         # Job CRUD, applicants, worker search, invites, ratings
    │   └── admin.py            # Verification, moderation, users, reports, audit log
    ├── templates/              # Frontend HTML (Jinja2)
    └── static/                 # Frontend CSS & JS
        ├── css/style.css
        └── js/app.js
```

## Run Locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/seed_data.py
python run.py
```

Open `http://127.0.0.1:5000`.

### Tests

```bash
pytest -v
```

### Optional: MySQL

Copy `.env.example` to `.env`, set `DATABASE_URL=mysql+pymysql://USER:PASSWORD@localhost:3306/kelasa_connect`, create the database (`docs/mysql_schema.sql`), and run `python scripts/seed_data.py`.
