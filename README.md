# PathFinder: College Major Satisfaction & Reality Monitor

Full-stack Django (templates) + PostgreSQL / Supabase. No SQLite.

Current phase: **IM2 Phase 2, core feature: Student Experience Survey (F-04)** on top of the Phase 1 Account Feature.

## Core feature: Student Experience Survey
College students submit one survey response per degree program: year level, satisfaction and difficulty ratings (1 to 5),
study hours per week, challenges faced (pick any), key learnings and advice. Counselors and admins see read-only totals per program
(average satisfaction, difficulty, study hours, % who recommend, top challenges), and a program shows statistics only after it has
at least 5 responses (otherwise "Not enough data").

| URL | Who | What |
|---|---|---|
| `/surveys/` | student | list my responses (Read) |
| `/surveys/new/` | student | submit a response (Create) |
| `/surveys/<id>/` | student, owner only | view one response (Read) |
| `/surveys/<id>/edit/` | student, owner only | update a response (Update) |
| `/surveys/<id>/delete/` | student, owner only | delete a response (Delete) |
| `/surveys/summary/` | counselor, admin | totals per program |

Rules enforced (see the updated Business Rules): one program per response (BR-01), respondents never identified in any view (BR-02),
5-response minimum (BR-03), one response per student per program (BR-08), own records only (BR-09), rating and hour ranges (BR-10),
no responses for hidden programs (BR-12), responses deleted with the account (BR-14).
Fields of study, programs and challenge categories are managed by admins in Django admin (`/admin/`).
Individual responses are deliberately not available in Django admin.

## Setup
```bash
python -m venv .venv
source .venv/bin/activate         # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # Windows: copy; then edit .env
python manage.py makemigrations accounts surveys
python manage.py migrate
python manage.py seed_surveys --demo   # starter programs/challenges + 5 demo students with responses
python manage.py createsuperuser       # becomes role ADMIN automatically
python manage.py test
python manage.py runserver
```
Run `makemigrations accounts` BEFORE the first `migrate` (custom user model). Commit the generated `migrations/` folders.

### Database
- Local PostgreSQL: create a database named `pathfinder`, then set `DB_*` in `.env`.
- Supabase: Project Settings > Database > Connection string, paste it as `DATABASE_URL` and set `DB_SSL_REQUIRE=True`.

## Standard features (Phase 1)
- `/accounts/register/` registration (role: college student, high school student or counselor; admins are created by superuser)
- `/accounts/login/`, `/accounts/logout/` (POST)
- `/dashboard/` redirects to `/dashboard/admin/`, `/counselor/` or `/student/`; wrong role gets 403
- `/accounts/profile/` and `/accounts/profile/edit/` (own profile only; photo upload)

## Demo accounts (after `seed_surveys --demo`)
`demo_student1` to `demo_student5`, password `Demo-Pass-123!`. Create a counselor by registering on `/accounts/register/`,
and an admin with `createsuperuser`.

## Branches
`main` (stable) <- `develop` (integration) <- `feature/<name>` (one per feature). Merge through Pull Requests only.
