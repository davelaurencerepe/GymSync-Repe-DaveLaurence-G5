from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()


class UserRegistrationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.register_url = reverse('register')

    def test_registration_creates_member_by_default(self):
        data = {
            'username': 'newmember',
            'email': 'newmember@example.com',
            'first_name': 'New',
            'last_name': 'Member',
            'contact_number': '09123456789',
            'password1': 'StrongPassword123!',
            'password2': 'StrongPassword123!',
        }
        response = self.client.post(self.register_url, data)
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='newmember')
        self.assertEqual(user.role, User.Role.MEMBER)

    def test_registration_ignores_tampered_role_field(self):
        # Even if a malicious request injects role=ADMIN, it must stay MEMBER
        data = {
            'username': 'attacker',
            'email': 'attacker@example.com',
            'first_name': 'Attacker',
            'last_name': 'User',
            'role': 'ADMIN',
            'contact_number': '09123456789',
            'password1': 'StrongPassword123!',
            'password2': 'StrongPassword123!',
        }
        response = self.client.post(self.register_url, data)
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='attacker')
        self.assertEqual(user.role, User.Role.MEMBER)


class DashboardRoutingAndAccessTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='adminuser', password='password123', role=User.Role.ADMIN
        )
        self.staff_user = User.objects.create_user(
            username='staffuser', password='password123', role=User.Role.STAFF
        )
        self.coach_user = User.objects.create_user(
            username='coachuser', password='password123', role=User.Role.COACH
        )
        self.member_user = User.objects.create_user(
            username='memberuser', password='password123', role=User.Role.MEMBER
        )

    def test_dashboard_router_redirects_by_role(self):
        router_url = reverse('dashboard_router')

        # Admin -> admin_dashboard
        self.client.force_login(self.admin_user)
        self.assertRedirects(self.client.get(router_url), reverse('admin_dashboard'))

        # Staff -> staff_dashboard
        self.client.force_login(self.staff_user)
        self.assertRedirects(self.client.get(router_url), reverse('staff_dashboard'))

        # Coach -> coaching:dashboard
        self.client.force_login(self.coach_user)
        self.assertRedirects(self.client.get(router_url), reverse('coaching:dashboard'))

        # Member -> member_dashboard
        self.client.force_login(self.member_user)
        self.assertRedirects(self.client.get(router_url), reverse('member_dashboard'))

    def test_dashboard_access_control_forbidden_views(self):
        # Member trying to access Admin dashboard -> 403 Forbidden
        self.client.force_login(self.member_user)
        response = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(response.status_code, 403)

        # Member trying to access Staff dashboard -> 403 Forbidden
        response = self.client.get(reverse('staff_dashboard'))
        self.assertEqual(response.status_code, 403)

        # Staff trying to access Admin dashboard -> 403 Forbidden
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(response.status_code, 403)

        # Admin can access Admin dashboard
        self.client.force_login(self.admin_user)
        response = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(response.status_code, 200)

        # Staff can access Staff dashboard
        self.client.force_login(self.staff_user)
        response = self.client.get(reverse('staff_dashboard'))
        self.assertEqual(response.status_code, 200)

        # Member can access Member dashboard
        self.client.force_login(self.member_user)
        response = self.client.get(reverse('member_dashboard'))
        self.assertEqual(response.status_code, 200)
