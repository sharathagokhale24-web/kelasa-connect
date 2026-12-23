# Kelasa Connect (ಕೆಲಸ ಕನೆಕ್ಟ್)

A mobile-first local job and skill matching web portal for daily-wage and skilled workers in Karnataka, available in **Kannada and English**.

- **1. Frontend:** Live Platform Link — *(not deployed yet; add URL here after hosting)* · **Code:** [`frontend/`](./frontend/) ([Templates](./frontend/templates/) · [CSS](./frontend/static/css/style.css) · [JavaScript](./frontend/static/js/app.js))
- **2. Backend API:** Deployed on Render — *(not deployed yet; Render blueprint ready in [`render.yaml`](./render.yaml) — add Render URL here after hosting)* · **Code:** [`backend/`](./backend/) ([App](./backend/app/) · [Routes](./backend/app/blueprints/) · [Services](./backend/app/services/) · [Models](./backend/app/models.py) · [SQL Schema](./backend/docs/mysql_schema.sql))

---

## Table of Contents

1. [Overview](#1-overview)
2. [Features](#2-features)
3. [Tech Stack](#3-tech-stack)
4. [Getting Started](#4-getting-started)
   - [4.1 Prerequisites](#41-prerequisites)
   - [4.2 Clone the Repository](#42-clone-the-repository)
   - [4.3 Frontend](#43-frontend)
   - [4.4 Backend](#44-backend)
5. [Project Structure](#5-project-structure)
6. [Demo Credentials](#6-demo-credentials)
7. [Team](#7-team)

---

## 1. Overview

Finding daily-wage work often depends on personal networks or middlemen, leaving workers unaware of fair pay and nearby openings. **Kelasa Connect** (*kelasa* means "work" in Kannada) puts local jobs in one searchable, bilingual platform where workers and employers connect directly with transparent wages, location-aware matching, automatic trust screening, and privacy-first contact sharing.

---

## 2. Features

- **Bilingual UI (Kannada + English)** with a one-tap language switch on every page.
- **Phone + password login** (no email required; supports `+91` and spaces).
- **Tap-first onboarding** with large buttons, skill icon tiles, +/− experience steppers, district-grouped Karnataka localities (35 areas), and custom `"Other"` locality entry.
- **Transparent 0–100 matching engine** ranking jobs for workers and workers for employers by Skill (40%), Haversine Distance (30%), Availability (15%), and Wage fit (15%).
- **Two-way hiring flow** supporting worker applications, withdrawals, employer invitations, and atomic last-vacancy locking.
- **Server-side contact masking** keeping phone numbers and exact site addresses hidden from HTML until both sides accept, with Call, WhatsApp, and emergency family share links afterward.
- **Automatic verification & job screening** verifying clean employers and publishing clean jobs instantly; only flagged exceptions (scam phrases, extreme wages, embedded phones/links, duplicate spam, or 3+ distinct reports) go to the admin review queue.
- **Mutual 1–5 star ratings**, complaint reporting, login rate limiting (5/min → `429`), CSRF protection, XSS auto-escaping, activity audit log, and self-service account deletion/anonymization.

---

## 3. Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Jinja2 HTML Templates, Vanilla CSS (mobile-first), Vanilla JavaScript (`fetch` API) |
| **Backend** | Python 3.12, Flask 3.1, Flask-Login, Flask-WTF (CSRF), Werkzeug |
| **Database** | SQLAlchemy ORM (SQLite by default; MySQL 8 compatible via `DATABASE_URL`) |
| **Localization** | JSON dictionaries (`en.json`, `kn.json`) with automatic English fallback |
| **Deployment** | Render (`render.yaml` + Gunicorn) |
| **Testing** | pytest (26 unit, integration, security & verification tests) |

---

## 4. Getting Started

### 4.1 Prerequisites

- **Python 3.10+** *(on Windows, check "Add python.exe to PATH" during install)*
- **Git**

### 4.2 Clone the Repository

```bash
git clone https://github.com/sharathagokhale24-web/kelasa-connect.git
cd kelasa-connect
```

*(Shortcut: double-click [`start.bat`](./start.bat) on Windows or run [`./start.sh`](./start.sh) on macOS/Linux to set up and run everything in one step.)*

### 4.3 Frontend

All frontend files live in **[`frontend/`](./frontend/)**:

- HTML pages (Jinja2 templates): [`frontend/templates/`](./frontend/templates/)
- Stylesheet (mobile-first CSS): [`frontend/static/css/style.css`](./frontend/static/css/style.css)
- Interactions (wizard validation, custom locality, availability toggle): [`frontend/static/js/app.js`](./frontend/static/js/app.js)

No Node.js or build step is required—the Flask backend serves the `frontend/` templates and static assets directly.

### 4.4 Backend

All backend files live in **[`backend/`](./backend/)**:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS / Linux: source .venv/bin/activate

pip install -r backend/requirements.txt
python backend/scripts/seed_data.py
python backend/run.py
```

Open **`http://127.0.0.1:5000`** in your browser.

To run the automated test suite:

```bash
pytest -v backend/tests
```

To use **MySQL** instead of SQLite, copy [`.env.example`](./.env.example) to `.env`, set `DATABASE_URL=mysql+pymysql://USER:PASSWORD@localhost:3306/kelasa_connect`, create the database using [`backend/docs/mysql_schema.sql`](./backend/docs/mysql_schema.sql), and run `python backend/scripts/seed_data.py`.

---

## 5. Project Structure

```text
kelasa-connect/
├── frontend/                   # Frontend code (HTML, CSS, JS)
│   ├── templates/              # main, auth, worker, employer, admin, errors, macros
│   └── static/
│       ├── css/style.css
│       └── js/app.js
├── backend/                    # Backend code (Python, Flask, DB, Tests)
│   ├── run.py                  # Server entry point
│   ├── config.py               # Settings, matching weights & safety thresholds
│   ├── requirements.txt        # Python dependencies
│   ├── app/
│   │   ├── __init__.py         # Flask app factory (connects ../frontend)
│   │   ├── extensions.py       # SQLAlchemy, LoginManager, CSRFProtect
│   │   ├── models.py           # 13 relational database models
│   │   ├── seed_defaults.py    # 12 skills & 35 Karnataka areas (auto-seeded)
│   │   ├── i18n.py             # EN/KN translation helper
│   │   ├── translations/       # en.json, kn.json
│   │   ├── services/           # location, matching, verification, validators, security
│   │   └── blueprints/         # main, auth, worker, employer, admin routes
│   ├── scripts/seed_data.py    # Seeds demo users, jobs, applications & reports
│   ├── docs/mysql_schema.sql   # MySQL 8 reference schema
│   └── tests/                  # 26 pytest tests
├── render.yaml                 # Render deployment blueprint
├── start.bat                   # One-click Windows launcher
├── start.sh                    # One-command macOS/Linux launcher
├── .env.example                # Environment variable template
└── .gitignore
```

---

## 6. Demo Credentials

Created automatically by running `python backend/scripts/seed_data.py`:

| Role | Mobile Number | Password | Notes |
|---|---|---|---|
| **Admin** | `9000000001` | `Admin@12345` | Moderation queue, auto-screen, reports, audit log |
| **Worker (EN)** | `9845011101` | `Worker@123` | Ravi Kumar · Painter · Hebbal (1 job invite waiting) |
| **Worker (KN)** | `9845011102` | `Worker@123` | Lakshmi Devi · Cleaner · RT Nagar (Kannada default) |
| **Employer (Verified)** | `9900022201` | `Employer@123` | Suresh Constructions · Hebbal |
| **Employer (Pending)** | `9900022204` | `Employer@123` | Sri Ganesh Traders · Peenya |

---

## 7. Team

- **Sharath A Gokhale**
- **Likhith V**
- **Maroju Gnana Jatin**
- **Rohan Chaubey**
