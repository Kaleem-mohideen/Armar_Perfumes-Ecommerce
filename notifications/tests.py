from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Notification
from .services import notify

AJAX = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


class NotificationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(email="n@example.com", password="pw-123456")

    def test_notify_ignores_guests(self):
        from django.contrib.auth.models import AnonymousUser

        self.assertIsNone(notify(AnonymousUser(), "Hi"))
        self.assertIsNone(notify(None, "Hi"))
        self.assertIsNotNone(notify(self.user, "Hi"))

    def test_panel_and_list_require_login(self):
        self.assertEqual(self.client.get(reverse("notifications:panel")).status_code, 302)
        self.client.force_login(self.user)
        notify(self.user, "Order shipped", "On its way", url="/orders/history/")
        self.assertContains(self.client.get(reverse("notifications:panel")), "Order shipped")
        self.assertContains(self.client.get(reverse("notifications:list")), "Order shipped")

    def test_unread_badge_open_and_mark_all(self):
        self.client.force_login(self.user)
        first = notify(self.user, "One", url="/shop/")
        notify(self.user, "Two", url="https://evil.example.com/")
        home = self.client.get(reverse("core:home"))
        self.assertEqual(home.context["unread_notifications"], 2)
        self.assertRedirects(self.client.get(reverse("notifications:open", args=[first.pk])), "/shop/",
                             fetch_redirect_response=False)
        first.refresh_from_db()
        self.assertTrue(first.is_read)
        unsafe = Notification.objects.get(title="Two")
        response = self.client.get(reverse("notifications:open", args=[unsafe.pk]))
        self.assertRedirects(response, reverse("notifications:list"))
        notify(self.user, "Three")
        response = self.client.post(reverse("notifications:read_all"), **AJAX)
        self.assertEqual(response.json()["unread"], 0)
        self.assertFalse(self.user.notifications.filter(is_read=False).exists())
        # Non-JS fallback redirects back
        self.assertRedirects(self.client.post(reverse("notifications:read_all")), reverse("notifications:list"))

    def test_cannot_open_someone_elses(self):
        other = get_user_model().objects.create_user(email="o@example.com", password="pw-123456")
        item = notify(other, "Private")
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("notifications:open", args=[item.pk])).status_code, 404)
