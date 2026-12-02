from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from core.testing import make_product
from orders.models import Order

from .models import Combo, ComboItem
from .services import evaluate

AJAX = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}
CHECKOUT = {
    "email": "c@example.com", "phone_number": "+91 98765 43210", "full_name": "Combo Buyer",
    "line1": "1 Oud Street", "city": "Lucknow", "state": "Uttar Pradesh", "postal_code": "226001", "payment_method": "cod",
}


class ComboTests(TestCase):
    def setUp(self):
        self.oud, self.oud_v = make_product("Royal Oud", price="1000", notes={"heart": ["Oud"]})
        self.rose, self.rose_v = make_product("Taifi Rose", price="800", notes={"heart": ["Rose"]})
        self.combo = Combo.objects.create(name="Rose & Oud", discount_type="percent", discount_value=Decimal("10"))
        ComboItem.objects.create(combo=self.combo, variant=self.oud_v)
        ComboItem.objects.create(combo=self.combo, variant=self.rose_v)

    def fresh(self):
        return Combo.objects.with_items().get(pk=self.combo.pk)

    def test_pricing_types(self):
        combo = self.fresh()
        self.assertEqual(combo.regular_price, 1800)
        self.assertEqual(combo.price, 1620)
        self.assertEqual(combo.savings, 180)
        self.assertEqual(combo.savings_percent, 10)
        Combo.objects.filter(pk=combo.pk).update(discount_type="fixed_price", discount_value=1500)
        self.assertEqual(self.fresh().price, 1500)
        Combo.objects.filter(pk=combo.pk).update(discount_type="amount_off", discount_value=250)
        self.assertEqual(self.fresh().price, 1550)

    def test_evaluate_applies_each_bottle_once_and_suggests_missing(self):
        result = evaluate({self.oud_v.pk: 3, self.rose_v.pk: 1})
        self.assertEqual(len(result.applied), 1)
        self.assertEqual(result.applied[0].times, 1)
        self.assertEqual(result.discount, 180)
        partial = evaluate({self.oud_v.pk: 1})
        self.assertEqual(partial.discount, 0)
        self.assertEqual(partial.suggestions[0][1][0].variant, self.rose_v)

    def test_add_combo_to_bag_and_checkout_keeps_discount(self):
        response = self.client.post(reverse("offers:add", args=[self.combo.slug]), **AJAX)
        data = response.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["cart"]["count"], 2)
        self.assertEqual(data["cart"]["discount"], "₹180")
        self.assertIn("Combo savings", data["drawer_html"])
        self.client.post(reverse("orders:checkout"), CHECKOUT)
        order = Order.objects.get()
        self.assertEqual(order.discount, 180)
        self.assertEqual(order.discount_note, "Rose & Oud")
        self.assertEqual(order.total, 1800 - 180 + 99)  # 1,620 is below the free-shipping threshold

    def test_inactive_or_expired_combos_do_not_apply(self):
        from django.utils import timezone

        Combo.objects.filter(pk=self.combo.pk).update(ends_at=timezone.now() - timezone.timedelta(days=1))
        self.assertEqual(evaluate({self.oud_v.pk: 1, self.rose_v.pk: 1}).discount, 0)

    def test_offer_pages(self):
        self.assertContains(self.client.get(reverse("offers:list")), "Rose &amp; Oud")
        partial = self.client.get(reverse("offers:for_product", args=[self.oud.pk]), **AJAX)
        self.assertContains(partial, "This fragrance")
