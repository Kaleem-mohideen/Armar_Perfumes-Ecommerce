from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core.testing import make_product

from .models import WishlistItem

AJAX = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


class WishlistTests(TestCase):
    def setUp(self):
        self.product, _ = make_product()

    def test_guest_toggle_uses_session(self):
        url = reverse("wishlist:toggle", args=[self.product.pk])
        self.assertTrue(self.client.post(url, **AJAX).json()["saved"])
        self.assertEqual(self.client.session["wishlist"], [self.product.pk])
        self.assertFalse(self.client.post(url, **AJAX).json()["saved"])

    def test_guest_wishlist_is_merged_on_login(self):
        user = get_user_model().objects.create_user(email="w@example.com", password="pw-123456")
        self.client.post(reverse("wishlist:toggle", args=[self.product.pk]), **AJAX)
        self.client.post(reverse("accounts:login"), {"username": "w@example.com", "password": "pw-123456"})
        self.assertTrue(WishlistItem.objects.filter(user=user, product=self.product).exists())


class WishlistMenuPanelTests(TestCase):
    def setUp(self):
        self.product, self.variant = make_product()

    def test_panel_lists_saved_items_with_stay_in_menu_add_button(self):
        empty = self.client.get(reverse("wishlist:panel"))
        self.assertContains(empty, "Nothing saved yet")
        self.client.post(reverse("wishlist:toggle", args=[self.product.pk]), **AJAX)
        response = self.client.get(reverse("wishlist:panel"))
        self.assertContains(response, self.product.name)
        self.assertContains(response, "data-cart-stay")
        self.assertContains(response, f'value="{self.variant.pk}"')

    def test_menu_links_to_panel(self):
        home = self.client.get(reverse("core:home"))
        self.assertContains(home, 'data-menu-go="wishlist"')
        self.assertContains(home, reverse("wishlist:panel"))
