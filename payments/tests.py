from datetime import timedelta
from decimal import Decimal

from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model

from .models import MembershipPlan, Payment
from .forms import PaymentForm, MembershipPlanForm, WalkInPaymentForm

User = get_user_model()


class PaymentModelAndFormValidationTests(TestCase):
    def setUp(self):
        self.member = User.objects.create_user(
            username='gymmember', password='password123', role=User.Role.MEMBER
        )
        self.staff = User.objects.create_user(
            username='gymstaff', password='password123', role=User.Role.STAFF
        )
        self.plan = MembershipPlan.objects.create(
            name='Monthly Plan', duration_days=30, price=Decimal('1000.00')
        )

    def test_payment_period_end_calculated_automatically(self):
        today = timezone.localdate()
        payment = Payment.objects.create(
            member=self.member,
            plan=self.plan,
            recorded_by=self.staff,
            amount=Decimal('1000.00'),
            method='cash',
            payment_date=today,
            period_start=today,
        )
        expected_end = today + timedelta(days=30)
        self.assertEqual(payment.period_end, expected_end)

    def test_payment_form_rejects_future_payment_date(self):
        future_date = timezone.localdate() + timedelta(days=2)
        form_data = {
            'member': self.member.pk,
            'plan': self.plan.pk,
            'amount': '1000.00',
            'method': 'cash',
            'payment_date': future_date.isoformat(),
            'period_start': timezone.localdate().isoformat(),
        }
        form = PaymentForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('payment_date', form.errors)

    def test_payment_form_rejects_amount_less_than_plan_price(self):
        form_data = {
            'member': self.member.pk,
            'plan': self.plan.pk,
            'amount': '500.00',  # Plan price is 1000.00
            'method': 'cash',
            'payment_date': timezone.localdate().isoformat(),
            'period_start': timezone.localdate().isoformat(),
        }
        form = PaymentForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('amount', form.errors)

    def test_payment_form_valid(self):
        form_data = {
            'member': self.member.pk,
            'plan': self.plan.pk,
            'amount': '1000.00',
            'method': 'gcash',
            'payment_date': timezone.localdate().isoformat(),
            'period_start': timezone.localdate().isoformat(),
        }
        form = PaymentForm(data=form_data)
        self.assertTrue(form.is_valid())


class PaymentAccessControlAndCRUDTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user(
            username='adminuser', password='password123', role=User.Role.ADMIN
        )
        self.staff1 = User.objects.create_user(
            username='staffone', password='password123', role=User.Role.STAFF
        )
        self.staff2 = User.objects.create_user(
            username='stafftwo', password='password123', role=User.Role.STAFF
        )
        self.member = User.objects.create_user(
            username='gymmember', password='password123', role=User.Role.MEMBER
        )
        self.plan = MembershipPlan.objects.create(
            name='Quarterly', duration_days=90, price=Decimal('2700.00')
        )
        self.payment = Payment.objects.create(
            member=self.member,
            plan=self.plan,
            recorded_by=self.staff1,
            amount=Decimal('2700.00'),
            method='cash',
            payment_date=timezone.localdate(),
            period_start=timezone.localdate(),
        )

    def test_member_forbidden_from_staff_payment_pages(self):
        self.client.force_login(self.member)

        # List payments -> 403
        response = self.client.get(reverse('payments:list'))
        self.assertEqual(response.status_code, 403)

        # Create payment -> 403
        response = self.client.get(reverse('payments:create'))
        self.assertEqual(response.status_code, 403)

        # Member's own payments page -> 200
        response = self.client.get(reverse('payments:mine'))
        self.assertEqual(response.status_code, 200)

    def test_staff_can_view_and_create_payments(self):
        self.client.force_login(self.staff1)

        # Can view payment list
        response = self.client.get(reverse('payments:list'))
        self.assertEqual(response.status_code, 200)

        # Can record a payment
        today = timezone.localdate().isoformat()
        response = self.client.post(reverse('payments:create'), {
            'member': self.member.pk,
            'plan': self.plan.pk,
            'amount': '2700.00',
            'method': 'card',
            'payment_date': today,
            'period_start': today,
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Payment.objects.count(), 2)

    def test_staff_can_edit_own_payment_but_not_others(self):
        # Staff 1 recorded the payment -> Can edit
        self.client.force_login(self.staff1)
        response = self.client.get(reverse('payments:edit', kwargs={'pk': self.payment.pk}))
        self.assertEqual(response.status_code, 200)

        # Staff 2 did NOT record the payment -> 403 Forbidden
        self.client.force_login(self.staff2)
        response = self.client.get(reverse('payments:edit', kwargs={'pk': self.payment.pk}))
        self.assertEqual(response.status_code, 403)

    def test_staff_cannot_delete_payment(self):
        # Staff 1 attempts to delete -> 403 Forbidden (Admin only)
        self.client.force_login(self.staff1)
        response = self.client.post(reverse('payments:delete', kwargs={'pk': self.payment.pk}))
        self.assertEqual(response.status_code, 403)

    def test_admin_can_edit_and_delete_payment(self):
        self.client.force_login(self.admin)

        # Admin can edit even if recorded by staff
        response = self.client.get(reverse('payments:edit', kwargs={'pk': self.payment.pk}))
        self.assertEqual(response.status_code, 200)

        # Admin can delete
        response = self.client.post(reverse('payments:delete', kwargs={'pk': self.payment.pk}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Payment.objects.filter(pk=self.payment.pk).exists())


class MembershipPlanManagementTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user(
            username='adminuser', password='password123', role=User.Role.ADMIN
        )
        self.staff = User.objects.create_user(
            username='staffuser', password='password123', role=User.Role.STAFF
        )
        self.member = User.objects.create_user(
            username='gymmember', password='password123', role=User.Role.MEMBER
        )

    def test_plan_list_and_create_permissions(self):
        # Anonymous -> redirect to login
        response = self.client.get(reverse('payments:plan_list'))
        self.assertEqual(response.status_code, 302)

        # Member & Staff -> 403 Forbidden
        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse('payments:plan_list')).status_code, 403)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(reverse('payments:plan_list')).status_code, 403)

        # Admin -> 200 OK
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('payments:plan_list')).status_code, 200)

    def test_admin_can_create_edit_and_delete_plan(self):
        self.client.force_login(self.admin)

        # Create
        response = self.client.post(reverse('payments:plan_create'), {
            'name': 'Weekly Pass',
            'duration_days': 7,
            'price': '350.00',
        })
        self.assertEqual(response.status_code, 302)
        plan = MembershipPlan.objects.get(name='Weekly Pass')

        # Edit
        response = self.client.post(reverse('payments:plan_edit', kwargs={'pk': plan.pk}), {
            'name': 'Weekly Pass Plus',
            'duration_days': 7,
            'price': '400.00',
        })
        self.assertEqual(response.status_code, 302)
        plan.refresh_from_db()
        self.assertEqual(plan.name, 'Weekly Pass Plus')
        self.assertEqual(plan.price, Decimal('400.00'))

        # Delete unused plan -> Success
        response = self.client.post(reverse('payments:plan_delete', kwargs={'pk': plan.pk}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(MembershipPlan.objects.filter(pk=plan.pk).exists())

    def test_plan_with_payments_cannot_be_deleted(self):
        self.client.force_login(self.admin)
        plan = MembershipPlan.objects.create(name='Annual', duration_days=365, price=Decimal('10000.00'))
        Payment.objects.create(
            member=self.member,
            plan=plan,
            recorded_by=self.admin,
            amount=Decimal('10000.00'),
            method='cash',
            payment_date=timezone.localdate(),
            period_start=timezone.localdate(),
        )

        # Attempt to delete plan -> Redirects with error message, plan remains intact
        response = self.client.post(reverse('payments:plan_delete', kwargs={'pk': plan.pk}))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(MembershipPlan.objects.filter(pk=plan.pk).exists())


class WalkInPaymentTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.staff = User.objects.create_user(
            username='gymstaff', password='password123', role=User.Role.STAFF
        )
        self.member = User.objects.create_user(
            username='gymmember', password='password123', role=User.Role.MEMBER
        )

    def test_staff_can_record_walkin_payment_without_member_account(self):
        self.client.force_login(self.staff)
        today = timezone.localdate().isoformat()
        response = self.client.post(reverse('payments:walkin_create'), {
            'walkin_name': 'Carlos Yulo',
            'walkin_contact': '09181112222',
            'plan': '',
            'amount': '150.00',
            'method': 'cash',
            'payment_date': today,
            'notes': 'Day pass guest',
        })
        self.assertEqual(response.status_code, 302)

        walkin = Payment.objects.get(walkin_name='Carlos Yulo')
        self.assertTrue(walkin.is_walkin)
        self.assertIsNone(walkin.member)
        self.assertEqual(walkin.payer_name, 'Carlos Yulo')

    def test_walkin_payment_does_not_leak_into_member_portal(self):
        Payment.objects.create(
            walkin_name='Secret Guest',
            amount=Decimal('150.00'),
            method='cash',
            payment_date=timezone.localdate(),
            period_start=timezone.localdate(),
        )
        self.client.force_login(self.member)
        response = self.client.get(reverse('payments:mine'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Secret Guest')
