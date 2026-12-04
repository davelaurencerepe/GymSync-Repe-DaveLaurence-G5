import io
import tempfile

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client, override_settings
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


class ProfilePhotoTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='adminphoto', password='password123', role=User.Role.ADMIN
        )

    def test_profile_photo_upload_displays_on_profile_and_dashboard(self):
        buf = io.BytesIO()
        Image.new('RGB', (10, 10), color='blue').save(buf, format='PNG')
        upload = SimpleUploadedFile('avatar.png', buf.getvalue(), content_type='image/png')

        with tempfile.TemporaryDirectory() as tmp_media:
            with override_settings(MEDIA_ROOT=tmp_media):
                self.client.force_login(self.admin_user)
                response = self.client.post(reverse('profile'), {
                    'first_name': 'Admin',
                    'last_name': 'User',
                    'email': 'adminphoto@example.com',
                    'contact_number': '09170001111',
                    'profile_photo': upload,
                })
                self.assertEqual(response.status_code, 302)

                self.admin_user.refresh_from_db()
                self.assertTrue(bool(self.admin_user.profile_photo))
                photo_url = self.admin_user.profile_photo.url

                profile_resp = self.client.get(reverse('profile'))
                self.assertContains(profile_resp, photo_url)

                dash_resp = self.client.get(reverse('admin_dashboard'))
                self.assertContains(dash_resp, photo_url)

                media_resp = self.client.get(photo_url)
                self.assertEqual(media_resp.status_code, 200)
                media_resp.close()

                # Change photo to a new image -> dashboard updates to the new URL
                buf2 = io.BytesIO()
                Image.new('RGB', (10, 10), color='green').save(buf2, format='PNG')
                upload2 = SimpleUploadedFile('avatar2.png', buf2.getvalue(), content_type='image/png')
                resp2 = self.client.post(reverse('profile'), {
                    'first_name': 'Admin',
                    'last_name': 'User',
                    'email': 'adminphoto@example.com',
                    'contact_number': '09170001111',
                    'profile_photo': upload2,
                })
                self.assertEqual(resp2.status_code, 302)
                self.admin_user.refresh_from_db()
                photo_url2 = self.admin_user.profile_photo.url
                self.assertNotEqual(photo_url, photo_url2)
                dash_resp2 = self.client.get(reverse('admin_dashboard'))
                self.assertContains(dash_resp2, photo_url2)
                self.assertNotContains(dash_resp2, photo_url)

                # Remove photo via profile_photo-clear -> dashboard reverts to default icon (no img)
                resp3 = self.client.post(reverse('profile'), {
                    'first_name': 'Admin',
                    'last_name': 'User',
                    'email': 'adminphoto@example.com',
                    'contact_number': '09170001111',
                    'profile_photo-clear': 'on',
                })
                self.assertEqual(resp3.status_code, 302)
                self.admin_user.refresh_from_db()
                self.assertFalse(bool(self.admin_user.profile_photo))
                dash_resp3 = self.client.get(reverse('admin_dashboard'))
                self.assertNotContains(dash_resp3, photo_url2)
