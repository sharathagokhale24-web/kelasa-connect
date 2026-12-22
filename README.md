# Kelasa Connect (ಕೆಲಸ ಕನೆಕ್ಟ್)

**Kelasa Connect** is a mobile-first local job and skill matching web portal for daily-wage and skilled workers across Karnataka, available in **Kannada and English**.

## Project Idea

Finding daily-wage work often depends on personal networks or middlemen, leaving workers unaware of fair pay and nearby openings. Kelasa Connect puts local jobs in one searchable platform with:

- **Direct wage transparency** — every job displays its daily wage upfront.
- **Simple, tap-first UI** — large buttons, skill icon tiles, district-grouped locality dropdowns (with custom area entry), and full Kannada/English support.
- **Transparent 0–100 matching** — ranks jobs for workers and workers for employers using Skill (40%), Distance via Haversine formula (30%), Availability (15%), and Wage fit (15%).
- **Two-way hiring** — workers can apply or withdraw; employers can invite workers; both sides can accept or decline.
- **Contact privacy** — phone numbers and exact site addresses stay hidden on the server until both sides accept.
- **Automatic verification & trust** — clean employers and jobs are automatically verified and published using rule-based safety checks; only flagged exceptions (scam phrases, extreme wages, embedded phone numbers/links, duplicate spam, or 3+ user reports) go to the admin review queue. Also includes login rate limiting, CSRF protection, and mutual 1–5 star ratings.

## Tech Stack

- **Frontend:** Jinja2 HTML templates, Vanilla CSS (mobile-first), Vanilla JavaScript (`frontend/`)
- **Backend:** Python, Flask, Flask-Login, Flask-WTF (CSRF), Werkzeug (`backend/`)
- **Database:** SQLAlchemy ORM (SQLite by default, MySQL-compatible via `DATABASE_URL`)
- **Localization:** JSON dictionaries (`en.json`, `kn.json`)
- **Testing:** pytest

## Project Structure

```text
kelasa-connect/
├── frontend/                   # FRONTEND (HTML templates, CSS, JS)
│   ├── templates/              # Jinja2 pages (main, auth, worker, employer, admin, errors)
│   └── static/
│       ├── css/style.css
│       └── js/app.js
├── backend/                    # BACKEND (Python / Flask / Database / Tests)
│   ├── run.py                  # Application entry point
│   ├── config.py               # App settings, matching weights, security limits
│   ├── requirements.txt        # Python dependencies
│   ├── app/
│   │   ├── __init__.py         # Flask app factory (serves ../frontend)
│   │   ├── extensions.py       # SQLAlchemy, LoginManager, CSRFProtect
│   │   ├── models.py           # Database models (13 tables)
│   │   ├── seed_defaults.py    # Default skills & Karnataka localities (auto-loaded)
│   │   ├── i18n.py             # Language loader (en/kn with fallback)
│   │   ├── translations/       # en.json, kn.json
│   │   ├── services/           # location, matching, verification, validators, security
│   │   └── blueprints/         # main, auth, worker, employer, admin routes
│   ├── scripts/
│   │   └── seed_data.py        # Seeds skills, localities, and sample data
│   ├── docs/
│   │   └── mysql_schema.sql    # MySQL 8 schema
│   └── tests/                  # Automated pytest suite
├── start.bat                   # One-click Windows launcher
├── start.sh                    # One-command macOS/Linux launcher
├── .env.example                # Environment variable template
└── .gitignore
```

## Quick Run (1 Step)

- **Windows:** Double-click `start.bat`
- **macOS / Linux:** Run `./start.sh`

Both scripts automatically create `.venv`, install dependencies, seed the database on first run, open `http://127.0.0.1:5000`, and start the server.

### Tests

```bash
cd backend
../.venv/bin/pytest -v        # Windows: ..\.venv\Scripts\pytest -v
```

### Optional: MySQL

Copy `.env.example` to `.env`, set `DATABASE_URL=mysql+pymysql://USER:PASSWORD@localhost:3306/kelasa_connect`, create the database (`backend/docs/mysql_schema.sql`), and run `python backend/scripts/seed_data.py`.
