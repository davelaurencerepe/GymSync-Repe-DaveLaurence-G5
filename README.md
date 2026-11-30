# GymSync

GymSync is a gym management web application built with Django and PostgreSQL (Supabase). It keeps member, membership, payment, and coaching records in one organized system, with role-based access for Admin, Staff, Coach, and Member users.

**Course:** IM2 / IT317 - Project Development 2 (Core Feature: Vertical Slice)
**Student:** Dave Laurence R. Repe
**Repository:** GymSync-Repe-DaveLaurence-G5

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

- **Backend:** Python, Django 6.1
- **Database:** PostgreSQL hosted on Supabase
- **Frontend:** Django templates, Bootstrap 5, Bootstrap Icons
- **Version control:** Git and GitHub (main / develop / feature branches)

---

## Features

### Standard Features (Project Development 1)

- Account registration
- Login and logout
- Role-based dashboard redirect (see [User Roles](#user-roles))
- User profile (view and edit details)

### Core Feature: Membership Payment Logging (Project Development 2)

Staff and Admin users record membership payments for gym members. Each payment is linked to a membership plan, and the membership expiry date is calculated automatically from the plan duration. Members can log in and see their own membership status, expiry date, and payment history.

**How the flow works**

1. Staff or Admin opens **Membership Payments** from the dashboard.
2. They click **Record Payment**, choose a member and a plan, and enter the amount, method, and dates.
3. The system validates the form, saves the payment to PostgreSQL, and computes the "valid until" date (`period_start` + plan duration).
4. The member opens **Membership & Payments** on their dashboard and sees an ACTIVE or EXPIRED status, the valid-until date, and their payment history.

**CRUD operations**

| Operation | Who can do it |
|-----------|---------------|
| Create (record a payment) | Admin, Staff |
| Read (list and search all payments) | Admin, Staff |
| Read (own payments and membership status) | Member (own records only) |
| Update (edit a payment) | Admin (any payment), Staff (only payments they recorded) |
| Delete | Admin only |

**Validation and messages**

- Amount must be greater than 0
- Amount cannot be less than the selected plan price
- Payment date cannot be in the future
- Member and plan are required
- Success and error messages are shown after each action

**Access control**

- Only logged-in users can access any payment page
- Members cannot open the payments management pages (403 Forbidden)
- Each payment stores the staff or admin user who recorded it (`recorded_by`)
- Members can only see their own payments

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

**User** (custom model, `accounts.User`): extends `AbstractUser` with `role` (ADMIN, STAFF, COACH, MEMBER; default MEMBER), `contact_number`, and `profile_photo`.

**MembershipPlan**: `name`, `duration_days`, `price`

**Payment**

| Field | Type | Notes |
|-------|------|-------|
| member | ForeignKey -> User | the member who paid |
| plan | ForeignKey -> MembershipPlan | |
| recorded_by | ForeignKey -> User | staff/admin who recorded it |
| amount | Decimal | greater than 0 |
| method | Choice | cash, gcash, card, bank |
| payment_date | Date | |
| period_start | Date | |
| period_end | Date | computed from plan duration |
| notes | Text | optional |
| created_at | DateTime | auto |

**Enrollment**

| Field | Type | Notes |
|-------|------|-------|
| member | OneToOneField -> User | one coach per member |
| coach | ForeignKey -> User | |
| enrolled_at | DateTime | auto |

**Plan** (a coach's workout or meal plan, separate from `MembershipPlan`)

| Field | Type | Notes |
|-------|------|-------|
| coach | ForeignKey -> User | |
| member | ForeignKey -> User | |
| plan_type | Choice | WORKOUT, MEAL |
| title | Char | |
| details | Text | one item per line suggested |
| created_at / updated_at | DateTime | auto |

**TrainingSession**

| Field | Type | Notes |
|-------|------|-------|
| coach | ForeignKey -> User | |
| member | ForeignKey -> User | |
| title | Char | |
| date | Date | |
| start_time / end_time | Time | |
| notes | Char | optional |

**Relationships:** one User has many Payments (as member), one User has many recorded Payments (as recorded_by), and one MembershipPlan has many Payments. One coach has many Enrollments, Plans, and TrainingSessions. A member has at most one Enrollment, and can have many Plans and TrainingSessions.

---

## URL Routes

| URL | Purpose | Access |
|-----|---------|--------|
| `/register/` | Create an account | Public |
| `/login/` | Log in | Public |
| `/logout/` | Log out (POST) | Logged in |
| `/dashboard/` | Redirects to the dashboard for the user's role | Logged in |
| `/profile/` | View and edit profile | Logged in |
| `/payments/` | List and search all payments | Admin, Staff |
| `/payments/new/` | Record a payment | Admin, Staff |
| `/payments/<id>/edit/` | Edit a payment | Admin, Staff (own records) |
| `/payments/<id>/delete/` | Delete a payment | Admin |
| `/payments/mine/` | My membership and payment history | Logged in (own data) |
| `/coaching/` | Coach dashboard | Coach |
| `/coaching/members/<member_id>/` | Enrolled member details | Coach |
| `/coaching/plans/` | List and filter plans | Coach |
| `/coaching/plans/new/` | Create a plan | Coach |
| `/coaching/plans/<id>/edit/` | Edit a plan | Coach (own) |
| `/coaching/plans/<id>/delete/` | Delete a plan | Coach (own) |
| `/coaching/schedule/` | Schedule calendar | Coach |
| `/coaching/schedule/new/` | Schedule a session | Coach |
| `/coaching/schedule/<id>/edit/` | Edit a session | Coach (own) |
| `/coaching/schedule/<id>/delete/` | Delete a session | Coach (own) |
| `/coaching/my-coach/` | Choose a coach or view plans and sessions | Member |
| `/coaching/enroll/<coach_id>/` | Enroll with a coach (POST) | Member |
| `/coaching/leave/` | Leave current coach (POST) | Member |

---

## Setup Instructions

### 1. Clone the repository

```
git clone https://github.com/davelaurencerepe/GymSync-Repe-DaveLaurence-G5.git
cd GymSync-Repe-DaveLaurence-G5
```

### 2. Create and activate a virtual environment

```
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```
pip install -r requirements.txt
```

### 4. Create the `.env` file

Create a file named `.env` in the project root (next to `manage.py`). Do not commit it. It is already listed in `.gitignore`.

```
SECRET_KEY=your-secret-key
DEBUG=True
DB_NAME=postgres
DB_USER=postgres.your-project-ref
DB_PASSWORD=your-database-password
DB_HOST=your-supabase-pooler-host
DB_PORT=5432
```

Get the database values from your Supabase project: **Connect -> Session pooler**.

### 5. Apply migrations

```
python manage.py migrate
```

### 6. Add the membership plans

```
python manage.py shell
```
```python
from payments.models import MembershipPlan
MembershipPlan.objects.create(name="Monthly", duration_days=30, price=1000)
MembershipPlan.objects.create(name="Quarterly", duration_days=90, price=2700)
MembershipPlan.objects.create(name="Annual", duration_days=365, price=10000)
exit()
```

### 7. Create an admin account

```
python manage.py createsuperuser
```
Then open `/admin/accounts/user/` and set the user's **role** to Admin. Use the same page to set other users' roles to Staff, Coach, or Member.

To try the coaching feature, you need one Coach account and one Member account. Log in as the Member and enroll with the Coach first, because a coach can only assign plans and sessions to enrolled members.

### 8. Run the server

```
python manage.py runserver
```
Open http://127.0.0.1:8000/

### 9. Run automated tests

Run the complete test suite for accounts, payments, and coaching:
```
python manage.py test accounts payments coaching
```
Tests automatically use a fast, isolated SQLite in-memory database and verify form validations, role-based access control, expiry date calculations, plan CRUD, and walk-in flows.

---

## Branching Strategy

- `main`: stable code only, no direct commits
- `develop`: integration branch created from `main`
- `feature/<feature-name>`: one branch per feature, created from `develop`

Workflow: feature branch -> Pull Request into `develop` -> when the increment is done, Pull Request from `develop` into `main`. Merged feature branches are kept.

Feature branches in this phase:

- `feature/payment-models-views`
- `feature/payment-templates`
- `feature/pd2-docs`

---

## Project Structure

```
GymSync/
├── accounts/            # custom user, roles, auth, dashboards, profile
├── coaching/            # coach role: enrollment, plans, schedule
│   └── templates/coaching/
├── dashboard/
├── payments/            # core feature: models, forms, views, urls, templates
│   └── templates/payments/
├── gymsync_project/     # settings and root URLs
├── templates/accounts/  # login, register, profile, dashboards
├── manage.py
└── requirements.txt
```

---

## Notes

- `.env` is not included in the repository. Create it as shown above.
- The database is hosted on Supabase, so an internet connection is required to run the app.
