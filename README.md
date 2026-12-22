# Kelasa Connect (ಕೆಲಸ ಕನೆಕ್ಟ್)

A **mobile-first local job and skill matching portal** for daily-wage and skilled workers in Karnataka, built in **Kannada & English**.

Kelasa Connect closes the information and trust gap between local workers (painters, plumbers, electricians, carpenters, masons, cleaners, drivers, etc.) and households, contractors, and small businesses — with **zero middlemen**, **transparent daily wages**, **rule-based 0–100 matching**, **admin verification**, and **server-side contact privacy**.

---

## ✨ Features Built

- **Bilingual (Kannada + English)** toggle on every page (`app/translations/en.json` & `kn.json`).
- **Phone + Password Authentication** (no email required) with Werkzeug password hashing, login rate limiting (5 attempts/min), and CSRF protection.
- **Tap-First Registration Wizards**: 3-step Worker signup (skill icon tiles, +/− experience steppers, travel limit pills) and 2-step Employer signup.
- **Transparent 0–100 Matching Engine**: Skill (40) + Distance via Haversine (30) + Availability (15) + Wage ratio (15) — works both ways (*Jobs for You* and *Matching Workers*).
- **Two-Way Hiring Flow**: Workers can *apply* or withdraw; employers can *invite*; both sides can accept/reject.
- **Server-Side Contact Masking**: Phone numbers and exact site addresses are completely omitted from HTML until mutual acceptance.
- **Atomic Vacancy Protection**: Concurrent acceptances can never exceed `workers_needed`; the job automatically switches to `filled`.
- **Trust & Safety**: New employers start pending (capped at 2 jobs held for review), suspicious wages auto-flag, 3 separate reports auto-hide a job for review, scam warnings on every listing, and every contact reveal is logged.
- **Ratings & Reviews**: Mutual 1–5 star ratings after acceptance.
- **Emergency Contact Safety Share**: One-tap WhatsApp message to share job address & employer phone with family.
- **Admin Panel**: Overview dashboard, employer verification, job moderation, user suspend/reactivate, applications viewer, complaint reports queue, and activity log.
- **DPDP-Friendly Privacy**: No Aadhaar/ID collection, consent checkbox, and self-service account anonymization/deletion.
- **Automated Tests**: 19 pytest tests covering matching math, T1–T8 scenarios, race-safe acceptance, contact masking, RBAC, XSS escaping, rate limiting, and report auto-hide.

---

## 🗂️ Project Structure (Frontend vs Backend)

```text
kelasa-connect/
├── run.py                      # Starts the web server (python run.py)
├── config.py                   # App settings, matching weights, security limits
├── requirements.txt            # Python libraries needed to run the app
├── .env.example                # Safe template for secrets (copy to .env locally)
├── .gitignore                  # Protects .env, database, and .venv from GitHub
├── scripts/
│   └── seed_data.py            # Adds 12 skills, 35 Karnataka areas & demo accounts
├── docs/
│   ├── DESIGN_AND_FIXES.md     # Flaws found in the original design & our fixes
│   └── mysql_schema.sql        # Reference MySQL schema for viva/reports
├── tests/                      # Automated pytest tests (unit, flow, security)
└── app/
    ├── __init__.py             # Creates the Flask app & connects everything
    ├── extensions.py           # Database, login manager, CSRF setup
    ├── models.py               # 13 database tables (User, Worker, Job, etc.)
    ├── i18n.py                 # Kannada/English text helper with English fallback
    ├── translations/           # en.json & kn.json (UI text dictionaries)
    ├── services/               # Backend "brain" logic
    │   ├── location.py         # Haversine distance & bounding-box filter
    │   ├── matching.py         # 0-100 rule-based matching engine
    │   ├── validators.py       # Server-side input checks (phone, wage, dates)
    │   └── security.py         # Roles, rate limiter, contact gate, atomic accept
    ├── blueprints/             # Backend routes (URLs -> Python functions)
    │   ├── main.py             # Home, browse jobs, job details, help, privacy
    │   ├── auth.py             # Login, logout, register, account deletion
    │   ├── worker.py           # Worker dashboard, apply, invites, profile
    │   ├── employer.py         # Post/edit jobs, accept/reject, invite workers
    │   └── admin.py            # Verification, moderation, reports, logs
    ├── templates/              # FRONTEND HTML (Jinja2 templates)
    └── static/                 # FRONTEND styling & interactivity
        ├── css/style.css       # Mobile-first CSS design system
        └── js/app.js           # Password eye, steppers, wizard, live toggle
```

---

## 🚀 How to Run Locally (Beginner Guide)

> **Prerequisites:** Install **Python 3.10+** from https://www.python.org/downloads/
> (On Windows, check the box **"Add python.exe to PATH"** during installation.)

### 1. Open the project folder in a terminal (or VS Code Terminal)

```bash
cd kelasa-connect
```

### 2. Create & activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

*(You'll see `(.venv)` appear at the start of your terminal line.)*

### 3. Install packages

```bash
pip install -r requirements.txt
```

### 4. (Optional) Create your local `.env` file

Copy `.env.example` to `.env` and replace `SECRET_KEY` with any long random string.
*By default the app uses SQLite (`instance/kelasa_connect.db`), so you don't need to install MySQL to run it!*

### 5. Load sample Karnataka data

```bash
python scripts/seed_data.py
```

### 6. Start the server

```bash
python run.py
```

Open your browser and go to: **http://127.0.0.1:5000**

To test on a phone connected to the same Wi-Fi, find your laptop's IP (`ipconfig` on Windows, `ip a` or `ifconfig` on macOS/Linux) and open `http://<your-ip>:5000`.

---

## 🔑 Demo Login Accounts (from `seed_data.py`)

| Role | Mobile Number | Password | Notes |
|---|---|---|---|
| **Admin** | `9000000001` | `Admin@12345` | Full moderation & verification panel |
| **Worker** | `9845011101` | `Worker@123` | Ravi Kumar · Painter · Hebbal (has 1 job invite) |
| **Worker** | `9845011102` | `Worker@123` | Lakshmi Devi · Cleaner · RT Nagar (Kannada default) |
| **Employer (Verified)** | `9900022201` | `Employer@123` | Suresh Constructions · Hebbal |
| **Employer (Pending)** | `9900022204` | `Employer@123` | Sri Ganesh Traders · Peenya |

---

## 🧪 Run Automated Tests

```bash
pytest -v
```

---

## 🐬 Switching from SQLite to MySQL (Optional)

1. Create an empty database in MySQL:
   ```sql
   CREATE DATABASE kelasa_connect CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
2. Add this line to your `.env` file:
   ```env
   DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/kelasa_connect
   ```
3. Run `python scripts/seed_data.py` — SQLAlchemy automatically creates all tables in MySQL and seeds them!

---

## 📤 How to Upload This Project to GitHub

1. Create a free account at https://github.com (if you don't have one).
2. Click **New Repository** → name it `kelasa-connect` → keep **Public** or **Private** → do **NOT** tick "Add a README" → click **Create repository**.
3. Open a terminal inside the `kelasa-connect` folder and run:
   ```bash
   git init
   git add .
   git status
   ```
   *(Verify `.env`, `.venv/`, and `instance/` do NOT appear in `git status` — `.gitignore` hides them automatically!)*
4. Commit and push:
   ```bash
   git commit -m "Initial commit: Kelasa Connect bilingual job matching portal"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/kelasa-connect.git
   git push -u origin main
   ```

---

## ⚠️ Note on Kannada Translations

The Kannada labels in `app/translations/kn.json` and seeded skill/area names should be reviewed by a native Kannada speaker before any public pilot.
