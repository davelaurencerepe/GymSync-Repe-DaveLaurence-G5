import calendar as pycal
from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import role_required
from .forms import PlanForm, SessionForm
from .models import Enrollment, Plan, TrainingSession

User = get_user_model()


# ---------------------------------------------------------------- COACH ----

@role_required(["COACH"])
def coach_dashboard(request):
    today = timezone.localdate()
    enrollments = Enrollment.objects.filter(coach=request.user).select_related("member")
    upcoming_qs = TrainingSession.objects.filter(
        coach=request.user, date__gte=today
    ).select_related("member")
    return render(request, "coaching/dashboard.html", {
        "enrollments": enrollments,
        "member_count": enrollments.count(),
        "plan_count": Plan.objects.filter(coach=request.user).count(),
        "upcoming_count": upcoming_qs.count(),
        "upcoming": upcoming_qs[:5],
    })


@role_required(["COACH"])
def member_detail(request, member_id):
    enrollment = get_object_or_404(
        Enrollment.objects.select_related("member"), member_id=member_id, coach=request.user
    )
    today = timezone.localdate()
    return render(request, "coaching/member_detail.html", {
        "enrollment": enrollment,
        "m": enrollment.member,
        "workout_plans": Plan.objects.filter(
            coach=request.user, member_id=member_id, plan_type=Plan.PlanType.WORKOUT),
        "meal_plans": Plan.objects.filter(
            coach=request.user, member_id=member_id, plan_type=Plan.PlanType.MEAL),
        "sessions": TrainingSession.objects.filter(
            coach=request.user, member_id=member_id, date__gte=today),
    })


# ---- Plans (Create / Read / Update / Delete) ----

@role_required(["COACH"])
def plan_list(request):
    plans = Plan.objects.filter(coach=request.user).select_related("member")
    plan_type = request.GET.get("type", "")
    if plan_type in Plan.PlanType.values:
        plans = plans.filter(plan_type=plan_type)
    else:
        plan_type = ""
    return render(request, "coaching/plan_list.html", {"plans": plans, "plan_type": plan_type})


@role_required(["COACH"])
def plan_create(request):
    initial = {}
    if request.GET.get("member"):
        initial["member"] = request.GET["member"]
    if request.GET.get("type") in Plan.PlanType.values:
        initial["plan_type"] = request.GET["type"]
    form = PlanForm(request.POST or None, coach=request.user, initial=initial)
    if request.method == "POST" and form.is_valid():
        plan = form.save(commit=False)
        plan.coach = request.user
        plan.save()
        messages.success(request, "Plan saved and assigned to the member.")
        return redirect("coaching:plan_list")
    return render(request, "coaching/form.html", {
        "form": form, "title": "Create Plan", "back_url": reverse("coaching:plan_list"),
    })


@role_required(["COACH"])
def plan_update(request, pk):
    plan = get_object_or_404(Plan, pk=pk, coach=request.user)
    form = PlanForm(request.POST or None, instance=plan, coach=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Plan updated.")
        return redirect("coaching:plan_list")
    return render(request, "coaching/form.html", {
        "form": form, "title": "Edit Plan", "back_url": reverse("coaching:plan_list"),
    })


@role_required(["COACH"])
def plan_delete(request, pk):
    plan = get_object_or_404(Plan, pk=pk, coach=request.user)
    if request.method == "POST":
        plan.delete()
        messages.success(request, "Plan deleted.")
        return redirect("coaching:plan_list")
    return render(request, "coaching/confirm_delete.html", {
        "label": f"{plan.get_plan_type_display()}: {plan.title}",
        "back_url": reverse("coaching:plan_list"),
    })


# ---- Schedule calendar ----

def _calendar_redirect(d):
    return redirect(f"{reverse('coaching:calendar')}?year={d.year}&month={d.month}")


@role_required(["COACH"])
def schedule_calendar(request):
    today = timezone.localdate()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
        first = date(year, month, 1)
        if not 2000 <= year <= 2100:
            raise ValueError
    except ValueError:
        first = today.replace(day=1)

    weeks = pycal.Calendar(firstweekday=6).monthdatescalendar(first.year, first.month)
    sessions = TrainingSession.objects.filter(
        coach=request.user, date__range=(weeks[0][0], weeks[-1][-1])
    ).select_related("member")
    by_day = {}
    for s in sessions:
        by_day.setdefault(s.date, []).append(s)

    grid = [
        [{"date": d, "in_month": d.month == first.month, "is_today": d == today,
          "sessions": by_day.get(d, [])} for d in week]
        for week in weeks
    ]
    return render(request, "coaching/calendar.html", {
        "grid": grid,
        "first": first,
        "prev": (first - timedelta(days=1)).replace(day=1),
        "next": (first + timedelta(days=32)).replace(day=1),
        "today": today,
    })


@role_required(["COACH"])
def session_create(request):
    initial = {}
    if request.GET.get("member"):
        initial["member"] = request.GET["member"]
    if request.GET.get("date"):
        initial["date"] = request.GET["date"]
    form = SessionForm(request.POST or None, coach=request.user, initial=initial)
    if request.method == "POST" and form.is_valid():
        session = form.save(commit=False)
        session.coach = request.user
        session.save()
        messages.success(request, "Session added to your calendar.")
        return _calendar_redirect(session.date)
    return render(request, "coaching/form.html", {
        "form": form, "title": "Schedule a Session", "back_url": reverse("coaching:calendar"),
    })


@role_required(["COACH"])
def session_update(request, pk):
    session = get_object_or_404(TrainingSession, pk=pk, coach=request.user)
    form = SessionForm(request.POST or None, instance=session, coach=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Session updated.")
        return _calendar_redirect(session.date)
    return render(request, "coaching/form.html", {
        "form": form, "title": "Edit Session", "back_url": reverse("coaching:calendar"),
    })


@role_required(["COACH"])
def session_delete(request, pk):
    session = get_object_or_404(TrainingSession, pk=pk, coach=request.user)
    if request.method == "POST":
        d = session.date
        session.delete()
        messages.success(request, "Session deleted.")
        return _calendar_redirect(d)
    return render(request, "coaching/confirm_delete.html", {
        "label": f"{session.title} on {session.date:%b %d, %Y}",
        "back_url": reverse("coaching:calendar"),
    })


# --------------------------------------------------------------- MEMBER ----

@role_required(["MEMBER"])
def my_coach(request):
    enrollment = Enrollment.objects.filter(member=request.user).select_related("coach").first()
    ctx = {"enrollment": enrollment}
    if enrollment:
        today = timezone.localdate()
        mine = Plan.objects.filter(member=request.user, coach=enrollment.coach)
        ctx["workout_plans"] = mine.filter(plan_type=Plan.PlanType.WORKOUT)
        ctx["meal_plans"] = mine.filter(plan_type=Plan.PlanType.MEAL)
        ctx["sessions"] = TrainingSession.objects.filter(
            member=request.user, coach=enrollment.coach, date__gte=today)
    else:
        ctx["coaches"] = (
            User.objects.filter(role=User.Role.COACH)
            .annotate(member_count=Count("enrolled_members"))
            .order_by("first_name", "username")
        )
    return render(request, "coaching/my_coach.html", ctx)


@role_required(["MEMBER"])
@require_POST
def enroll(request, coach_id):
    coach = get_object_or_404(User, pk=coach_id, role=User.Role.COACH)
    _, created = Enrollment.objects.get_or_create(member=request.user, defaults={"coach": coach})
    if created:
        messages.success(request, f"You are now enrolled with Coach {coach.get_full_name() or coach.username}.")
    else:
        messages.error(request, "You are already enrolled with a coach. Leave your current coach first.")
    return redirect("coaching:my_coach")


@role_required(["MEMBER"])
@require_POST
def unenroll(request):
    deleted, _ = Enrollment.objects.filter(member=request.user).delete()
    if deleted:
        messages.success(request, "You have left your coach.")
    return redirect("coaching:my_coach")