# GymSync

GymSync is a gym management web application built with Django and PostgreSQL (Supabase) and deployed on Render. It manages member accounts, membership plans, member and walk-in payments, and coach-member training workflows in one mobile-responsive, role-based system for **Admin**, **Staff**, **Coach**, and **Member** users.

- **Deployment Link:** https://gymsync-repe-davelaurence-g5.onrender.com
- **GitHub Repository:** https://github.com/davelaurencerepe/GymSync-Repe-DaveLaurence-G5
- **Course:** CSIT327 – Information Management 2 (Project Development 1–4)
- **Student:** Dave Laurence R. Repe (Section G5)

---

## Test Accounts

*(Test passwords only; note that Render's free tier may take ~30–50 seconds to wake up on the first load after inactivity.)*

| Role | Username | Password |
|------|----------|----------|
| **Admin** | `AdminTest` | `araykopo` |
| **Staff** | `StaffTest` | `araykopo` |
| **Coach** | `CoachTest` | `araykopo` |
| **Member** | `davelaurence` | `arpahol` |

---

## User Roles

| Role | Page after login | What they can do |
|------|------------------|------------------|
| Admin | Admin Dashboard | Manage payments (create, view, edit, delete); manage users through Django admin* |
| Staff | Membership Payments | Record and view payments; edit the payments they recorded |
| Coach | Coach Dashboard | View enrolled members, post workout and meal plans, schedule training sessions |
| Member | Member Dashboard | View their own membership and payments; enroll with a coach and view their plans and sessions |

\* Django admin also requires the account to have staff status (`is_staff`) and the needed permissions. A superuser has both. Setting the role to Admin alone does not grant them.

---

## Tech Stack

- **Backend:** Python 3.13+, Django 6.1.3, Gunicorn 27.0.1
- **Database:** PostgreSQL hosted on Supabase (`psycopg` 3.3.9)
- **Static & Media Serving:** WhiteNoise 6.12.0 (`CompressedStaticFilesStorage`), Django media serving
- **Frontend:** Django templates, Bootstrap 5.3.3, Bootstrap Icons 1.11.3 (mobile-responsive)
- **Hosting:** Render (Web Service, `main` branch, HTTPS)
- **Version Control:** Git and GitHub (`main` / `develop` / feature, fix, hardening, test, deploy, docs branches)

---

## Features

### 1. Accounts, Dashboards & Profile (Standard Features + Hardening)
- **Public Registration (`/register/`):** Always assigns the `MEMBER` role on signup (role field removed from public registration).
- **Login / Logout & Role Routing (`/login/`, `/logout/`, `/dashboard/`):** Automatically routes users to their role-specific dashboard (`Admin`, `Staff`, `Coach`, or `Member`).
- **Profile Management (`/profile/`):** View and edit user details, with a hover/tap avatar editor (**Change** / **Remove** with instant live preview) that syncs profile photos across `/profile/` and all role dashboards.
- **Custom Error Pages & Mobile Responsiveness:** Custom dark-themed `404.html` and `500.html` pages when `DEBUG=False`, collapsible mobile navbars, responsive tables, and touch-friendly forms.

### 2. Membership Plans & Payment Management (Core Feature)
- **Membership Plan CRUD (`/payments/plans/`):** Admin-only Create, Read, Update, and Delete pages for gym plans (`name`, `duration_days`, `price`), with `ProtectedError` protection when payments reference a plan.
- **Member Payments (`/payments/new/`):** Staff and Admin record payments for registered members; `period_end` (`Valid Until`) is computed automatically as `period_start + plan.duration_days`.
- **Walk-In Payments (`/payments/walk-in/`):** Staff and Admin record day-pass / walk-in guest payments (`walkin_name`, optional `walkin_contact`, optional plan or custom amount) without requiring the guest to register an account. Walk-in records are isolated from member portals.
- **Role-Scoped Edit & Delete:** Admin can edit or delete any payment; Staff can edit only payments they recorded (`recorded_by`) and cannot delete records.
- **Member Self-Service (`/payments/mine/`):** Members see their `ACTIVE` / `EXPIRED` membership pass status, latest expiry date, and personal payment history.
- **Validation & Data Integrity:** Server-side checks require `amount > 0`, `amount >= plan.price` (when a plan is chosen), and `payment_date <= today`; multi-step saves are wrapped in `transaction.atomic()`.

### 3. Coaching Portal (`coaching`)
- **Member View (`/coaching/my-coach/`):** Members browse coaches, enroll with one coach at a time, unenroll, and view their assigned workout plans, meal/nutrition suggestions, and upcoming training sessions.
- **Coach View (`/coaching/`):** Coaches manage enrolled members, create/edit/delete Workout & Meal plans scoped to their enrolled members, and schedule sessions on a monthly calendar with past-date and overlapping time-slot validation.

---

### Coaching Feature: Coach Role

Members choose a coach. The coach then posts workout plans and meal suggestions for them and schedules training sessions.

**How the flow works**

1. A Member opens **My Coach** on their dashboard and clicks **Enroll** beside an available coach.
2. The Coach sees the member on the **Coach Dashboard**, which also shows the number of enrolled members, plans posted, and upcoming sessions.
3. The Coach creates workout plans or meal/nutrition suggestions and schedules sessions for that member.
4. The Member sees the plans and upcoming sessions on the **My Coach** page.
5. A Member can leave their coach, then enroll with another one.

**Operations**

| Operation | Who can do it |
|-----------|---------------|
| View available coaches | Member (when not enrolled) |
| Enroll with or leave a coach | Member |
| View enrolled members and their details | Coach (own members only) |
| Create plans | Coach (for own enrolled members) |
| Read, update, delete plans | Coach (own plans only) |
| Create sessions | Coach (for own enrolled members) |
| Read (calendar), update, delete sessions | Coach (own sessions only) |
| View plans and upcoming sessions | Member (their own, from their current coach) |

The plan list can be filtered by Workout or Meal. The schedule is shown as a monthly calendar.

**Validation**

- A member can have only one coach at a time
- Plan title needs at least 3 characters, and plan details at least 5
- A new session, or a changed session date, cannot be in the past
- Session end time must be later than the start time
- A coach cannot have overlapping sessions
- The member selected for a plan or session must be enrolled with that coach

**Access control**

- Coach pages are limited to the Coach role, and enrollment pages to the Member role (superusers pass both role checks)
- Visitors who are not logged in are redirected to the login page
- Other roles get 403 Forbidden
- Enrolling and leaving accept POST requests only
- Coaches cannot open the payments management pages

**Note:** Leaving a coach removes the enrollment but does not delete existing plans or sessions. The member no longer sees them while not enrolled with that coach, and sees them again after re-enrolling with the same coach. The former coach still has them in their plan list and calendar.

---

## Database Design

- **`accounts.User`** (custom `AbstractUser`): `role` (`ADMIN`, `STAFF`, `COACH`, `MEMBER`), `contact_number`, `profile_photo`
- **`payments.MembershipPlan`**: `name` (unique), `duration_days`, `price`
- **`payments.Payment`**: `member` (FK → User, nullable for walk-ins, `PROTECT`), `walkin_name`, `walkin_contact`, `plan` (FK → MembershipPlan, nullable for custom walk-in passes, `PROTECT`), `recorded_by` (FK → User, `SET_NULL`), `amount`, `method`, `payment_date`, `period_start`, `period_end` (computed), `notes`, `created_at`
- **`coaching.Enrollment`**: `member` (OneToOne → User, `CASCADE`), `coach` (FK → User, `CASCADE`), `enrolled_at`
- **`coaching.Plan`**: `coach` (FK → User), `member` (FK → User), `plan_type` (`WORKOUT`, `MEAL`), `title`, `details`, `created_at`, `updated_at`
- **`coaching.TrainingSession`**: `coach` (FK → User), `member` (FK → User), `title`, `date`, `start_time`, `end_time`, `notes`

---

## URL Routes

| URL | Purpose | Access |
|-----|---------|--------|
| `/register/` | Create a Member account | Public |
| `/login/` | Log in | Public |
| `/dashboard/` | Redirect to role-specific dashboard | Logged in |
| `/dashboard/admin/` | Admin dashboard | Admin |
| `/dashboard/staff/` | Staff dashboard | Staff |
| `/dashboard/member/` | Member dashboard | Member |
| `/profile/` | View/edit profile & hover avatar photo | Logged in |
| `/payments/` | List & search member and walk-in payments | Admin, Staff |
| `/payments/new/` | Record a member payment | Admin, Staff |
| `/payments/walk-in/` | Record a walk-in guest payment | Admin, Staff |
| `/payments/<id>/edit/` | Edit a payment | Admin, Staff (own records) |
| `/payments/<id>/delete/` | Delete a payment | Admin |
| `/payments/mine/` | View own membership status & payments | Logged in (own data) |
| `/payments/plans/` | List membership plans | Admin |
| `/payments/plans/new/` | Create a membership plan | Admin |
| `/payments/plans/<id>/edit/` | Edit a membership plan | Admin |
| `/payments/plans/<id>/delete/` | Delete an unused membership plan | Admin |
| `/coaching/` | Coach dashboard, plans, & schedule calendar | Coach |
| `/coaching/my-coach/` | Browse/enroll with a coach & view plans/sessions | Member |

---

## Local Setup & Testing

### 1. Clone and activate virtual environment
```bash
git clone https://github.com/davelaurencerepe/GymSync-Repe-DaveLaurence-G5.git
cd GymSync-Repe-DaveLaurence-G5
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure `.env`
Create a `.env` file next to `manage.py` (never committed; listed in `.gitignore`):
```env
SECRET_KEY=your-secret-key
DEBUG=True
DB_NAME=postgres
DB_USER=postgres.your-project-ref
DB_PASSWORD=your-database-password
DB_HOST=your-supabase-session-pooler-host
DB_PORT=5432
```

### 3. Migrate & run locally
```bash
python manage.py migrate
python manage.py runserver
```
Open http://127.0.0.1:8000/.

### 4. Run automated tests
```bash
python manage.py test
```
Runs all **19 tests** across `accounts` and `payments` using an isolated in-memory SQLite database (`if 'test' in sys.argv` in `gymsync_project/settings.py`), verifying registration defaults, role routing, access control, form validation, plan CRUD, walk-in payments, and profile photo upload/change/removal.

---

## Deployment Steps (Render + Supabase)

1. **Prepared production configuration (`deploy/production-settings` → `develop` → `main`):**
   - Added `gunicorn` and `whitenoise` (and aligned `psycopg` / `psycopg-binary` `3.3.9`) in `requirements.txt`.
   - Updated `gymsync_project/settings.py` so `DEBUG` defaults to `False`, `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` read environment variables and Render's `RENDER_EXTERNAL_HOSTNAME`, `SECURE_PROXY_SSL_HEADER` trusts Render's HTTPS proxy, and WhiteNoise serves `STATIC_ROOT` (`staticfiles/`).
2. **Created Web Service on Render:**
   - Connected GitHub repository `davelaurencerepe/GymSync-Repe-DaveLaurence-G5` on branch **`main`**, region **Singapore (Southeast Asia)**, Compute **Free**.
   - **Build Command:** `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
   - **Start Command:** `gunicorn gymsync_project.wsgi:application`
3. **Configured Environment Variables on Render:**
   - Set `PYTHON_VERSION=3.13.7`, `DEBUG=False`, production `SECRET_KEY`, Supabase Session Pooler credentials (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`), `ALLOWED_HOSTS=gymsync-repe-davelaurence-g5.onrender.com`, and `CSRF_TRUSTED_ORIGINS=https://gymsync-repe-davelaurence-g5.onrender.com`.
4. **Verified live deployment over HTTPS in Incognito:**
   - Confirmed public access, role logins, core CRUD operations, Django Admin static CSS, mobile layout, and custom `404` page at https://gymsync-repe-davelaurence-g5.onrender.com.

---

## Project Structure

```text
GymSync-Repe-DaveLaurence-G5/
├── accounts/            # Custom User model, auth, dashboards, profile, tests
├── coaching/            # Coach portal: enrollments, workout/meal plans, calendar
├── dashboard/           # App scaffold
├── payments/            # Core feature: MembershipPlan CRUD, member & walk-in payments, tests
├── gymsync_project/     # Settings (env-driven prod/dev), root URLs, WSGI
├── templates/           # Shared error pages (404/500) & account/dashboard templates
├── docs/                # PD2 report, PD3 hardening report, and Final SRS PDF
├── manage.py
└── requirements.txt
```
