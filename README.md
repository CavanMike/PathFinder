# PathFinder: College Major Satisfaction & Reality Monitor

Full-stack Django + hosted PostgreSQL (Supabase) web application deployed on Render. No SQLite.

- **Live Deployment:** https://pathfinder-t3ef.onrender.com
- **GitHub Repository:** https://github.com/CavanMike/PathFinder
- **Final SRS:** [`docs/PathFinder-Cavan-RhougeMike-G7-SRS.pdf`](docs/PathFinder-Cavan-RhougeMike-G7-SRS.pdf)
- **Author:** Cavan, Rhouge Mike S. (Section G7 — CSIT327 Information Management 2)

> **Note:** Hosted on Render's free tier, which sleeps after 15 minutes of inactivity. The first request after sleeping may take 30–60 seconds to wake up.

---

## Test Accounts (Per Role)

*(Test credentials only — passwords are case-sensitive.)*

| Role | Username | Password | Dashboard / Access |
|---|---|---|---|
| **Administrator** | `akoni58v2` | `rhougemike` | `/dashboard/admin/`, `/admin/`, `/surveys/summary/` |
| **Guidance Counselor** | `rizal` | `rhougemike` | `/dashboard/counselor/`, `/surveys/summary/`, `/explore/compare/` |
| **College Student** | `Roma123` | `Rhougemike` | `/dashboard/student/`, `/surveys/` (CRUD on own responses) |
| **High School Student** | `Hing` | `Rhougemike` | `/dashboard/highschool/`, `/surveys/summary/`, `/explore/` |

Additional seeded accounts (`demo_student1` to `demo_student5`, password `Demo-Pass-123!`) supply sample survey responses across all four fields of study so the public Explore analytics work immediately.

---

## Implemented Features

### Standard Features (Account & Role Management)
- `/accounts/register/` — self-registration for College Student, High School Student, or Guidance Counselor (Administrators are created only via `createsuperuser`)
- `/accounts/login/` and `/accounts/logout/` (CSRF-protected POST only)
- `/dashboard/` — redirects to role-specific dashboard (`/dashboard/admin/`, `/dashboard/counselor/`, `/dashboard/student/`, `/dashboard/highschool/`); cross-role access returns HTTP 403
- `/accounts/profile/` and `/accounts/profile/edit/` — own profile only with optional photo upload (max 2 MB)

### Core Feature: Student Experience Survey (`F-04`)
College students submit one survey response per degree program (year level 1–6, satisfaction and difficulty ratings 1–5, recommendation flag, weekly study hours 0–80, challenges faced, key learnings, and advice) with full Create, Read, Update (including moving to another active program), and Delete for the owner only.

| URL | Who | What |
|---|---|---|
| `/surveys/` | College Student | List own submitted responses |
| `/surveys/new/` | College Student | Submit a new response |
| `/surveys/<id>/`, `/edit/`, `/delete/` | Owner only | View, edit, or delete (POST confirmation) own response |
| `/surveys/summary/` | Counselor, Admin, High School | Read-only anonymized totals per program |

### Explore Pages (Public — No Login Required)
| URL | Feature |
|---|---|
| `/explore/` | **F-01** Interactive dashboard: top-rated majors, most challenging courses, overall sentiment |
| `/explore/programs/` | **F-05** Search by program name/code, filter by field of study and year level |
| `/explore/programs/<id>/` | **F-02** Satisfaction & rating visualizer with gauges, bar charts, and challenge breakdown |
| `/explore/heatmap/` | **F-03** Challenge heatmap by field of study |
| `/explore/compare/` | **F-06** Side-by-side comparison of two different programs |
| `/explore/compare/export/?a=<id>&b=<id>` | **F-07** ReportLab PDF comparison summary (each export logged anonymously) |

**F-08:** Responsive layout adapting to desktop, tablet, and mobile viewports.

### Business Rules & Hardening
- Enforces **BR-01 through BR-14** across Django forms, views, and PostgreSQL constraints (`UniqueConstraint`, `CheckConstraint`, `CASCADE` / `PROTECT` foreign keys, `transaction.atomic()`).
- Custom `400`, `403`, `403_csrf`, `404`, and `500` error templates with `DJANGO_DEBUG=False` in production.
- 92 automated unit and integration tests (`accounts/tests.py`, `surveys/tests.py`, `explore/tests.py`).

---

## Deployment Steps Followed (Render + Supabase)

1. **Hosted PostgreSQL Database (Supabase):**
   - Created a PostgreSQL project on Supabase (`aws-0-ap-northeast-1.pooler.supabase.com:5432`) and copied the Session Pooler URI.
   - Verified connectivity with `python check_db.py`, applied all migrations (`python manage.py migrate`), and seeded starter programs, challenge categories, test role accounts, and 31 sample survey responses (`python manage.py seed_surveys --demo`).
2. **Production Configuration (`deploy/production-settings`):**
   - Added `gunicorn` and `whitenoise` to `requirements.txt`.
   - Configured `WhiteNoiseMiddleware` and `CompressedStaticFilesStorage` in `config/settings.py` so `collectstatic` assets load with `DEBUG = False`.
   - Configured `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` (including automatic `RENDER_EXTERNAL_HOSTNAME` support), `SECURE_PROXY_SSL_HEADER`, `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, and secure session/CSRF cookies when `DJANGO_HTTPS=True`.
   - Added `build.sh` (`pip install -r requirements.txt`, `python manage.py collectstatic --no-input`, `python manage.py migrate --no-input`) and `render.yaml`.
   - Merged `deploy/production-settings` → `develop` → `main` via Pull Requests.
3. **Render Web Service Setup:**
   - Created a Free Python Web Service on Render connected to `CavanMike/PathFinder` on branch **`main`**.
   - Set **Build Command** to `./build.sh` and **Start Command** to `gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2`.
   - Configured production environment variables on Render (never committed to code):
     - `DJANGO_DEBUG=False`
     - `DJANGO_HTTPS=True`
     - `DB_SSL_REQUIRE=True`
     - `DJANGO_SECRET_KEY=<generated 50+ char random key>`
     - `DATABASE_URL=<Supabase PostgreSQL URI>`
4. **Live Verification:**
   - Confirmed HTTPS access at https://pathfinder-t3ef.onrender.com, WhiteNoise CSS delivery (`/static/css/pathfinder.css`), custom 404 page (`/does-not-exist/`), role-based login, survey CRUD persistence on Supabase, public Explore dashboards, and PDF comparison export.

---

## Local Setup

```bash
python -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # Fill in DJANGO_SECRET_KEY and DATABASE_URL
python manage.py migrate
python manage.py seed_surveys --demo
python manage.py createsuperuser  # Automatically assigned ADMIN role
python manage.py test
python manage.py runserver
```

## Branching Workflow

`main` (production / deployed) ← `develop` (integration) ← `feature/<name>`, `fix/<issue>`, or `deploy/<task>`. All changes are merged through Pull Requests.
