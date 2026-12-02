from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Address

User = get_user_model()


class UserModelTests(TestCase):
    def test_create_user_uses_email_and_normalises_it(self):
        user = User.objects.create_user(email="Jane@Example.COM", password="s3cret-pass")
        self.assertEqual(user.email, "jane@example.com")
        self.assertFalse(hasattr(user, "username") and user.username)
        self.assertTrue(user.check_password("s3cret-pass"))
        self.assertFalse(user.is_staff)

    def test_create_superuser(self):
        admin = User.objects.create_superuser(email="admin@example.com", password="x-strong-pass")
        self.assertTrue(admin.is_staff and admin.is_superuser)

    def test_login_is_case_insensitive(self):
        User.objects.create_user(email="jane@example.com", password="s3cret-pass")
        self.assertTrue(self.client.login(username="JANE@example.com", password="s3cret-pass"))

    def test_first_address_becomes_default_and_only_one_default(self):
        user = User.objects.create_user(email="a@example.com", password="pw-123456")
        first = Address.objects.create(user=user, full_name="A", phone_number="+91 98765 43210", line1="1",
                                       city="Pune", state="MH", postal_code="411001")
        self.assertTrue(first.is_default)
        second = Address.objects.create(user=user, full_name="B", phone_number="+91 98765 43210", line1="2",
                                        city="Pune", state="MH", postal_code="411001", is_default=True)
        first.refresh_from_db()
        self.assertFalse(first.is_default)
        self.assertTrue(second.is_default)


class AuthViewTests(TestCase):
    def test_signup_logs_user_in(self):
        response = self.client.post(reverse("accounts:signup"), {
            "first_name": "Aisha", "last_name": "Khan", "email": "aisha@example.com",
            "password1": "Velvet-Oud-2024", "password2": "Velvet-Oud-2024",
        })
        self.assertRedirects(response, reverse("accounts:dashboard"))
        self.assertTrue(User.objects.filter(email="aisha@example.com").exists())

    def test_signup_rejects_duplicate_email(self):
        User.objects.create_user(email="aisha@example.com", password="pw-123456")
        response = self.client.post(reverse("accounts:signup"), {
            "first_name": "A", "email": "AISHA@example.com",
            "password1": "Velvet-Oud-2024", "password2": "Velvet-Oud-2024",
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("accounts:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response["Location"])


class LogoutAndErrorPageTests(TestCase):
    def test_logout_is_post_only_and_redirects_home(self):
        user = User.objects.create_user(email="l@example.com", password="pw-123456")
        self.client.force_login(user)
        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("core:home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_custom_404_page(self):
        from django.test import override_settings

        with override_settings(DEBUG=False):
            response = self.client.get("/this-page-does-not-exist/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "drifted away", status_code=404)


class PasswordReuseTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="p@example.com", password="Old-secret-42")

    def test_change_password_must_differ(self):
        self.client.force_login(self.user)
        url = reverse("accounts:password_change")
        response = self.client.post(url, {"old_password": "Old-secret-42", "new_password1": "Old-secret-42",
                                          "new_password2": "Old-secret-42"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("new_password2", response.context["form"].errors)
        self.assertIn("different", str(response.context["form"].errors["new_password2"]))
        response = self.client.post(url, {"old_password": "Old-secret-42", "new_password1": "New-secret-43",
                                          "new_password2": "New-secret-43"})
        self.assertRedirects(response, reverse("accounts:dashboard"))

    def test_reset_password_must_differ(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        start = self.client.get(reverse("accounts:password_reset_confirm",
                                        args=[uid, default_token_generator.make_token(self.user)]), follow=True)
        form_url = start.redirect_chain[-1][0]
        response = self.client.post(form_url, {"new_password1": "Old-secret-42", "new_password2": "Old-secret-42"})
        self.assertIn("new_password2", response.context["form"].errors)
        self.user.refresh_from_db()
        self.assertFalse(self.user.email_verified)  # nothing saved


class EmailVerificationTests(TestCase):
    def test_signup_sends_link_and_prefills_email(self):
        from django.core import mail

        page = self.client.get(reverse("accounts:signup"), {"email": "pre@example.com"})
        self.assertContains(page, 'value="pre@example.com"')
        self.client.post(reverse("accounts:signup"), {
            "first_name": "Noor", "email": "noor@example.com", "password1": "Saffron-Rose-77",
            "password2": "Saffron-Rose-77", "accepts_marketing": "on",
        })
        user = User.objects.get(email="noor@example.com")
        self.assertFalse(user.email_verified)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/account/verify-email/", mail.outbox[0].body)
        dashboard = self.client.get(reverse("accounts:dashboard"))
        self.assertContains(dashboard, "Confirm your email address")

    def test_verify_link_and_bad_tokens(self):
        from .verification import make_token

        user = User.objects.create_user(email="v@example.com", password="pw-123456")
        token = make_token(user)
        self.client.get(reverse("accounts:verify_email", args=["garbage"]))
        user.refresh_from_db()
        self.assertFalse(user.email_verified)
        # A link issued for an old email address stops working after the email changes
        User.objects.filter(pk=user.pk).update(email="changed@example.com")
        self.client.get(reverse("accounts:verify_email", args=[token]))
        user.refresh_from_db()
        self.assertFalse(user.email_verified)
        self.client.get(reverse("accounts:verify_email", args=[make_token(user)]))
        user.refresh_from_db()
        self.assertTrue(user.email_verified)
        self.assertIsNotNone(user.email_verified_at)

    def test_resend_and_email_change_resets_verification(self):
        from django.core import mail

        user = User.objects.create_user(email="c@example.com", password="pw-123456", email_verified=True)
        self.client.force_login(user)
        self.client.post(reverse("accounts:resend_verification"))
        self.assertEqual(len(mail.outbox), 0)  # already verified
        self.client.post(reverse("accounts:profile"), {"first_name": "C", "last_name": "", "email": "new@example.com",
                                                       "phone_number": "", "date_of_birth": ""})
        user.refresh_from_db()
        self.assertEqual(user.email, "new@example.com")
        self.assertFalse(user.email_verified)
        self.assertEqual(len(mail.outbox), 1)
        self.client.post(reverse("accounts:resend_verification"))
        self.assertEqual(len(mail.outbox), 2)
