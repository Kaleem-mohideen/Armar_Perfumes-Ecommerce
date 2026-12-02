from django.test import TestCase
from django.urls import reverse

from core.testing import make_product

AJAX = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


class CartTests(TestCase):
    def setUp(self):
        self.product, self.variant = make_product(stock=3, price="900")

    def test_add_via_ajax_returns_summary_and_drawer(self):
        response = self.client.post(reverse("cart:add"), {"variant_id": self.variant.pk, "quantity": 2}, **AJAX)
        data = response.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["cart"]["count"], 2)
        self.assertIn("Royal Oud", data["drawer_html"])

    def test_quantity_is_clamped_to_stock(self):
        self.client.post(reverse("cart:add"), {"variant_id": self.variant.pk, "quantity": 10}, **AJAX)
        self.assertEqual(self.client.session["cart"][str(self.variant.pk)], 3)

    def test_shipping_is_free_above_threshold(self):
        response = self.client.post(reverse("cart:add"), {"variant_id": self.variant.pk, "quantity": 3}, **AJAX)
        self.assertEqual(response.json()["cart"]["shipping"], "₹0")  # 2,700 > 1,999

    def test_update_and_remove(self):
        self.client.post(reverse("cart:add"), {"variant_id": self.variant.pk}, **AJAX)
        self.client.post(reverse("cart:update", args=[self.variant.pk]), {"quantity": 2}, **AJAX)
        self.assertEqual(self.client.session["cart"][str(self.variant.pk)], 2)
        self.client.post(reverse("cart:remove", args=[self.variant.pk]), **AJAX)
        self.assertEqual(self.client.session["cart"], {})

    def test_sold_out_variant_cannot_be_added(self):
        self.variant.stock_quantity = 0
        self.variant.save()
        response = self.client.post(reverse("cart:add"), {"variant_id": self.variant.pk}, **AJAX)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["ok"])

    def test_buy_now_redirects_to_checkout(self):
        response = self.client.post(reverse("cart:add"), {"variant_id": self.variant.pk, "buy_now": "1"})
        self.assertRedirects(response, reverse("orders:checkout"))


class SizeChoiceTests(TestCase):
    def setUp(self):
        from decimal import Decimal

        from catalog.models import ProductVariant

        self.product, self.small = make_product(stock=5, price="500")
        self.large = ProductVariant.objects.create(product=self.product, label="12 ml", volume_ml=Decimal("12"),
                                                   price=Decimal("1500"), stock_quantity=2)

    def test_swap_changes_size_and_clamps_to_stock(self):
        self.client.post(reverse("cart:add"), {"variant_id": self.small.pk, "quantity": 3})
        data = self.client.post(reverse("cart:swap", args=[self.small.pk]), {"variant_id": self.large.pk}, **AJAX).json()
        self.assertEqual(self.client.session["cart"], {str(self.large.pk): 2})
        self.assertIn("12 ml", data["drawer_html"])

    def test_swap_only_within_same_fragrance(self):
        other, other_v = make_product("Other", sku="OTHER-1")
        self.client.post(reverse("cart:add"), {"variant_id": self.small.pk})
        response = self.client.post(reverse("cart:swap", args=[self.small.pk]), {"variant_id": other_v.pk}, **AJAX)
        self.assertEqual(response.status_code, 404)

    def test_product_cards_offer_size_choice(self):
        response = self.client.get(reverse("catalog:product_list"))
        self.assertContains(response, 'data-size-option')
        self.assertContains(response, "12 ml")
