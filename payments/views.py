from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Max, ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import MembershipPlanForm, PaymentForm, WalkInPaymentForm
from .models import MembershipPlan, Payment

STAFF_ROLES = ("ADMIN", "STAFF")


def roles_required(*roles):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped(request, *args, **kwargs):
            if request.user.role not in roles and not request.user.is_superuser:
                raise PermissionDenied
            return view_func(request, *args, **kwargs)
        return _wrapped
    return decorator


staff_required = roles_required(*STAFF_ROLES)
admin_required = roles_required("ADMIN")


def can_edit(user, payment):
    # Admin can edit all; staff only the payments they recorded
    return user.role == "ADMIN" or payment.recorded_by_id == user.id


@staff_required
def payment_list(request):
    q = request.GET.get("q", "").strip()
    payments = Payment.objects.select_related("member", "plan", "recorded_by")
    if q:
        payments = payments.filter(
            Q(member__username__icontains=q)
            | Q(member__first_name__icontains=q)
            | Q(member__last_name__icontains=q)
            | Q(walkin_name__icontains=q)
            | Q(walkin_contact__icontains=q)
        )
    payments = list(payments)
    for p in payments:
        p.editable = can_edit(request.user, p)
    return render(request, "payments/payment_list.html", {"payments": payments, "q": q})


@staff_required
def payment_create(request):
    form = PaymentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            payment = form.save(commit=False)
            payment.recorded_by = request.user
            payment.save()
        messages.success(
            request,
            f"Payment recorded. Membership valid until {payment.period_end}.",
        )
        return redirect("payments:list")
    return render(request, "payments/payment_form.html",
                  {"form": form, "title": "Record Payment"})


@staff_required
def walkin_create(request):
    form = WalkInPaymentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            payment = form.save(commit=False)
            payment.member = None
            payment.period_start = payment.payment_date
            payment.recorded_by = request.user
            payment.save()
        messages.success(
            request,
            f"Walk-in payment recorded for {payment.payer_name} (₱{payment.amount}).",
        )
        return redirect("payments:list")
    return render(request, "payments/payment_form.html",
                  {"form": form, "title": "Record Walk-In Payment"})


@staff_required
def payment_update(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    if not can_edit(request.user, payment):
        raise PermissionDenied
    form_cls = WalkInPaymentForm if payment.is_walkin else PaymentForm
    form = form_cls(request.POST or None, instance=payment)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            updated = form.save(commit=False)
            if updated.is_walkin:
                updated.period_start = updated.payment_date
            updated.save()
        messages.success(request, "Payment updated.")
        return redirect("payments:list")
    title = "Edit Walk-In Payment" if payment.is_walkin else "Edit Payment"
    return render(request, "payments/payment_form.html",
                  {"form": form, "title": title})


@staff_required
def payment_delete(request, pk):
    if request.user.role != "ADMIN":
        raise PermissionDenied
    payment = get_object_or_404(Payment, pk=pk)
    if request.method == "POST":
        payment.delete()
        messages.success(request, "Payment deleted.")
        return redirect("payments:list")
    return render(request, "payments/payment_confirm_delete.html", {"payment": payment})


@login_required
def my_payments(request):
    payments = Payment.objects.filter(member=request.user).select_related("plan")
    expiry = payments.aggregate(latest=Max("period_end"))["latest"]
    is_active = bool(expiry and expiry >= timezone.localdate())
    return render(request, "payments/my_payments.html",
                  {"payments": payments, "expiry": expiry, "is_active": is_active})


@admin_required
def plan_list(request):
    plans = MembershipPlan.objects.annotate(
        payment_count=Count("payments")
    ).order_by("duration_days", "price", "name")
    return render(request, "payments/plan_list.html", {"plans": plans})


@admin_required
def plan_create(request):
    form = MembershipPlanForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        plan = form.save()
        messages.success(request, f'Plan "{plan.name}" created.')
        return redirect("payments:plan_list")
    return render(request, "payments/plan_form.html",
                  {"form": form, "title": "Add Membership Plan"})


@admin_required
def plan_update(request, pk):
    plan = get_object_or_404(MembershipPlan, pk=pk)
    form = MembershipPlanForm(request.POST or None, instance=plan)
    if request.method == "POST" and form.is_valid():
        plan = form.save()
        messages.success(request, f'Plan "{plan.name}" updated.')
        return redirect("payments:plan_list")
    return render(request, "payments/plan_form.html",
                  {"form": form, "title": "Edit Membership Plan"})


@admin_required
def plan_delete(request, pk):
    plan = get_object_or_404(MembershipPlan, pk=pk)
    payment_count = plan.payments.count()
    if request.method == "POST":
        try:
            plan.delete()
        except ProtectedError:
            messages.error(
                request,
                f'Cannot delete "{plan.name}" because it is linked to {payment_count} recorded payment(s).',
            )
            return redirect("payments:plan_list")
        messages.success(request, f'Plan "{plan.name}" deleted.')
        return redirect("payments:plan_list")
    return render(
        request,
        "payments/plan_confirm_delete.html",
        {"plan": plan, "payment_count": payment_count},
    )