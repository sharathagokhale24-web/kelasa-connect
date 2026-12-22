# Kelasa Connect — Demo Script & Viva Q&A Guide

## 5-Minute Live Demo Script

1. **Home Page (`/`)** — Show the clean mobile-first layout, big Worker/Employer buttons, zero-middleman value prop, and click **ಕನ್ನಡ ↔ EN** to demonstrate live bilingual switching.
2. **Browse Jobs (`/jobs`)** — Filter by skill chip (e.g., *Painter*) and show the **average posted daily wage** transparency bar.
3. **Worker Flow (`9845011101` / `Worker@123`)** — Log in as Ravi Kumar:
   - Click **I Am Available** → live JS `fetch()` updates the database without reloading the page (CSRF protected).
   - Open **Jobs for You** → explain the 0–100 score breakdown (Skill 40 · Distance 30 · Availability 15 · Wage 15).
   - Open *Interior House Painting (2BHK)* → prove the employer's phone number and exact address are **locked server-side** (not even in page source!).
   - Open **Applications** → show the pending employer invitation from *Nandi Interiors & Build*.
4. **Employer Flow (`9900022201` / `Employer@123`)** — Log in as Suresh Constructions:
   - Open *Compound Wall Masonry Work* → show accepted worker *Basavaraj M* with unlocked Call/WhatsApp buttons and rating option.
   - Show *Matching Workers* scored in reverse using the same matching function.
5. **Admin Panel (`9000000001` / `Admin@12345`)** — Show overview stats, unverified employer queue (*Sri Ganesh Traders*), pending job moderation, open reports, and the **Activity Log** showing login, applications, and contact views.
6. **Automated Tests** — Run `pytest -v` in terminal to show all **19/19** automated tests passing (T1–T8 + security + edge cases).

---

## Common Viva Questions & Simple Answers

**Q: Why Flask instead of React or Django?**
A: Flask + Jinja2 keeps the entire project small, readable, and easy to maintain with zero Node build step or separate API server. Pages render fast on budget phones and work offline on college Wi-Fi.

**Q: Why rule-based matching instead of Machine Learning?**
A: Rule-based scoring is transparent, works with zero training data (no cold-start problem), runs instantaneously, and lets workers clearly see *why* a job matched them (Skill / Distance / Availability / Wage).

**Q: How do you prevent fake jobs and scams?**
A: Four layers: (1) new employers start unverified and are capped at 2 jobs held for admin review, (2) unusually low/high daily wages auto-flag, (3) 3 separate user reports auto-hide a job back to review, and (4) contact details stay hidden on the server until mutual acceptance.

**Q: How do you stop two employers from over-hiring the last vacancy?**
A: An atomic conditional SQL `UPDATE` checks `workers_hired < workers_needed AND status = 'open'` inside a database transaction. If two requests arrive at the same millisecond, only one succeeds; the other rolls back cleanly.

**Q: How do you calculate distance without Google Maps API?**
A: Each locality in the `locations` table stores its latitude/longitude once. A rough bounding-box SQL query filters nearby candidates, then the **Haversine formula** computes exact straight-line distance in Python—completely free and offline.

**Q: Why SQLite now and MySQL later?**
A: SQLAlchemy ORM uses portable models and standard SQL, so beginners can run immediately with zero setup using SQLite, and switch to MySQL by changing one `DATABASE_URL` line in `.env`.
