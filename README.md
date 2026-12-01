# PathFinder: College Major Satisfaction & Reality Monitor

Full-stack Django (templates) + PostgreSQL / Supabase. No SQLite.

Current phase: **IM2 Phase 2.** Core feature: **Student Experience Survey (F-04)**, plus the public explore pages built from the survey data.

## Core feature: Student Experience Survey (F-04)
College students submit one survey response per degree program: year level, satisfaction and difficulty ratings (1 to 5),
study hours per week, challenges faced, key learnings and advice. Full create, read, update and delete, for the owner only.

| URL | Who | What |
|---|---|---|
| `/surveys/` | college student | list my responses |
| `/surveys/new/` | college student | submit a response |
| `/surveys/<id>/`, `/edit/`, `/delete/` | owner only | view, update, delete |
| `/surveys/summary/` | counselor, admin, high school | totals per program |

## Explore pages (public, no login needed)
| URL | Feature |
|---|---|
| `/explore/` | F-01 interactive dashboard: top-rated majors, most challenging courses, sentiment |
| `/explore/programs/` | F-05 search by name, filter by field of study and year level |
| `/explore/programs/<id>/` | F-02 satisfaction and rating visualizer: gauges and bar charts |
| `/explore/heatmap/` | F-03 challenge heatmap by field of study |
| `/explore/compare/` | F-06 side-by-side comparison of two different programs |
| `/explore/compare/export/?a=<id>&b=<id>` | F-07 PDF summary (each export is logged) |

F-08: the layout adapts to phone, tablet and desktop.

## Business rules enforced
One program per response (BR-01); respondents are never identified in any view, chart or export (BR-02); statistics only appear
with at least 5 responses, also within a year-level filter (BR-03); a comparison has exactly two different programs (BR-04);
program name unique within its field (BR-05); anyone can export a PDF and each export is logged with date and programs only (BR-06);
student-only submission (BR-07); one response per student per program (BR-08); own records only (BR-09); rating and hour ranges (BR-10);
no duplicate challenges in a response (BR-11); programs and categories managed by admins in Django admin (BR-12);
public browsing for prospective students (BR-13); responses deleted with the account (BR-14).

## Setup
```bash
python -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # Windows: copy; then edit .env
python manage.py makemigrations accounts surveys explore
python manage.py migrate
python manage.py seed_surveys --demo   # starter programs and challenges, plus 5 demo students with responses
python manage.py createsuperuser       # becomes role ADMIN automatically
python manage.py test
python manage.py runserver
```
Run `makemigrations accounts` BEFORE the first `migrate` (custom user model). Commit the generated `migrations/` folders.

### Database
- Local PostgreSQL: create a database named `pathfinder`, then set `DB_*` in `.env`.
- Supabase: Project Settings > Database > Connection string, paste it as `DATABASE_URL` and set `DB_SSL_REQUIRE=True`.

## Standard features (Phase 1)
- `/accounts/register/` registration (college student, high school student or counselor; admins are created by superuser)
- `/accounts/login/`, `/accounts/logout/` (POST)
- `/dashboard/` redirects to the dashboard for your role; the wrong role gets 403
- `/accounts/profile/` and `/accounts/profile/edit/` (own profile only; photo upload)

## Demo accounts (after `seed_surveys --demo`)
`demo_student1` to `demo_student5`, password `Demo-Pass-123!`. Register a counselor or high school account on
`/accounts/register/`, and create an admin with `createsuperuser`.

## Branches
`main` (stable) <- `develop` (integration) <- `feature/<name>` (one per feature). Merge through Pull Requests only.
