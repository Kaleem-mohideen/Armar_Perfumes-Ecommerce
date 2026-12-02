from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core.testing import make_product

from .models import Order

CHECKOUT = {
    "email": "Guest@Example.com", "phone_number": "+91 98765 43210", "full_name": "Guest Buyer",
    "line1": "12 Rose Lane", "city": "Lucknow", "state": "Uttar Pradesh", "postal_code": "226001",
    "payment_method": "cod",
}


class CheckoutTests(TestCase):
    def setUp(self):
        self.product, self.variant = make_product(stock=5, price="800")

    def _fill_cart(self, qty=2):
        self.client.post(reverse("cart:add"), {"variant_id": self.variant.pk, "quantity": qty})

    def test_empty_cart_redirects_to_shop(self):
        response = self.client.get(reverse("orders:checkout"))
        self.assertRedirects(response, reverse("catalog:product_list"))

    def test_guest_checkout_creates_order_and_decrements_stock(self):
        self._fill_cart(2)
        response = self.client.post(reverse("orders:checkout"), CHECKOUT)
        order = Order.objects.get()
        self.assertRedirects(response, reverse("orders:success", args=[order.number]))
        self.assertEqual(order.email, "guest@example.com")
        self.assertEqual(order.subtotal, 1600)
        self.assertEqual(order.shipping_cost, 99)
        self.assertEqual(order.total, 1699)
        self.assertEqual(order.items.get().quantity, 2)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 3)
        self.assertNotIn("cart", self.client.session)
        # The guest can view their own confirmation…
        self.assertEqual(self.client.get(reverse("orders:success", args=[order.number])).status_code, 200)

    def test_other_visitors_cannot_view_an_order(self):
        self._fill_cart()
        self.client.post(reverse("orders:checkout"), CHECKOUT)
        order = Order.objects.get()
        self.client.logout()
        self.client.cookies.clear()
        self.assertEqual(self.client.get(reverse("orders:detail", args=[order.number])).status_code, 404)

    def test_stock_is_rechecked_at_checkout(self):
        self._fill_cart(3)
        self.variant.stock_quantity = 1  # someone else bought it meanwhile
        self.variant.save()
        self.client.post(reverse("orders:checkout"), CHECKOUT)
        # The cart clamps to what is left, so the order is placed for the single remaining bottle.
        self.assertEqual(Order.objects.get().items.get().quantity, 1)

    def test_race_condition_raises_out_of_stock(self):
        """Stock bought by someone else between loading the bag and placing the order."""
        from django.test import RequestFactory
        from django.contrib.sessions.backends.db import SessionStore

        from cart.cart import Cart

        from .forms import CheckoutForm
        from .services import OutOfStockError, create_order_from_cart

        request = RequestFactory().post("/")
        request.session = SessionStore()
        cart = Cart(request)
        cart.add(self.variant, 3)
        list(cart)  # bag lines loaded (and cached) with 3 bottles
        type(self.variant).objects.filter(pk=self.variant.pk).update(stock_quantity=1)
        form = CheckoutForm(CHECKOUT)
        self.assertTrue(form.is_valid(), form.errors)
        with self.assertRaises(OutOfStockError):
            create_order_from_cart(cart, form)
        self.assertFalse(Order.objects.exists())

    def test_member_checkout_saves_address(self):
        user = get_user_model().objects.create_user(email="m@example.com", password="pw-123456")
        self.client.force_login(user)
        self._fill_cart()
        self.client.post(reverse("orders:checkout"), {**CHECKOUT, "save_address": "on"})
        self.assertEqual(user.orders.count(), 1)
        self.assertEqual(user.addresses.count(), 1)

    def test_track_order(self):
        self._fill_cart()
        self.client.post(reverse("orders:checkout"), CHECKOUT)
        order = Order.objects.get()
        response = self.client.get(reverse("orders:track"), {"number": order.number.lower(), "email": "guest@example.com"})
        self.assertContains(response, order.number)

    def test_tracking_timeline(self):
        order = Order(status=Order.Status.SHIPPED)
        states = [step["state"] for step in order.tracking_timeline]
        self.assertEqual(states, ["done", "done", "done", "current", "upcoming"])


class GuestOrderLinkingTests(TestCase):
    """Guest checkout ↔ accounts: account creation, claiming and private order links."""

    def setUp(self):
        self.product, self.variant = make_product(stock=20, price="800")
        self.User = get_user_model()

    def checkout(self, client=None, **data):
        client = client or self.client
        client.post(reverse("cart:add"), {"variant_id": self.variant.pk, "quantity": 1})
        response = client.post(reverse("orders:checkout"), {**CHECKOUT, **data})
        return response, Order.objects.order_by("-created_at").first()

    def test_create_account_at_checkout(self):
        from django.core import mail

        response, order = self.checkout(create_account="on", password="Sandal-wood-2024")
        user = self.User.objects.get(email="guest@example.com")
        self.assertEqual(order.user, user)
        self.assertFalse(user.email_verified)
        self.assertTrue(user.check_password("Sandal-wood-2024"))
        self.assertEqual((user.first_name, user.last_name), ("Guest", "Buyer"))
        self.assertEqual(user.addresses.get().postal_code, "226001")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)
        self.assertEqual(user.notifications.filter(kind="order").count(), 1)
        subjects = [m.subject for m in mail.outbox]
        self.assertTrue(any("Confirm your email" in s for s in subjects))
        self.assertTrue(any(order.number in s for s in subjects))

    def test_create_account_needs_new_email_and_strong_password(self):
        self.User.objects.create_user(email="guest@example.com", password="x-Long-pass-1")
        response, order = self.checkout(create_account="on", password="Sandal-wood-2024")
        self.assertIsNone(order)
        self.assertIn("email", response.context["form"].errors)
        self.User.objects.all().delete()
        response, order = self.checkout(create_account="on", password="123")
        self.assertIsNone(order)
        self.assertIn("password", response.context["form"].errors)
        response, order = self.checkout(create_account="on", password="")
        self.assertIn("password", response.context["form"].errors)

    def test_guest_order_joins_a_verified_account_only(self):
        unverified = self.User.objects.create_user(email="guest@example.com", password="x-Long-pass-1")
        _response, order = self.checkout()
        self.assertIsNone(order.user)
        unverified.email_verified = True
        unverified.save()
        _response, order2 = self.checkout()
        self.assertEqual(order2.user, unverified)
        self.assertEqual(unverified.notifications.count(), 1)

    def test_sign_in_claims_only_this_browsers_orders_until_verified(self):
        from django.test import Client

        # An older guest order with the same email from another device
        other_device = Client()
        _r, old_order = self.checkout(client=other_device)
        # This browser orders as guest, then signs in to an (unverified) account with that email
        _r, order = self.checkout()
        user = self.User.objects.create_user(email="guest@example.com", password="x-Long-pass-1")
        self.client.post(reverse("accounts:login"), {"username": "guest@example.com", "password": "x-Long-pass-1"})
        order.refresh_from_db()
        old_order.refresh_from_db()
        self.assertEqual(order.user, user)
        self.assertIsNone(old_order.user)  # not proven to be theirs yet

        # Confirming the email links the rest
        from accounts.verification import make_token

        response = self.client.get(reverse("accounts:verify_email", args=[make_token(user)]))
        self.assertRedirects(response, reverse("orders:history"))
        old_order.refresh_from_db()
        user.refresh_from_db()
        self.assertTrue(user.email_verified)
        self.assertEqual(old_order.user, user)

    def test_session_orders_with_other_email_are_not_claimed(self):
        _r, order = self.checkout(email="someone@else.com")
        user = self.User.objects.create_user(email="guest@example.com", password="x-Long-pass-1")
        self.client.force_login(user)
        self.client.post(reverse("accounts:login"), {"username": "guest@example.com", "password": "x-Long-pass-1"})
        order.refresh_from_db()
        self.assertIsNone(order.user)

    def test_password_reset_verifies_and_claims(self):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        from django.test import Client

        _r, order = self.checkout(client=Client())
        user = self.User.objects.create_user(email="guest@example.com", password="x-Long-pass-1")
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        url = reverse("accounts:password_reset_confirm", args=[uid, default_token_generator.make_token(user)])
        response = self.client.get(url, follow=True)
        self.client.post(response.redirect_chain[-1][0], {"new_password1": "Brand-new-pass-9", "new_password2": "Brand-new-pass-9"})
        user.refresh_from_db()
        order.refresh_from_db()
        self.assertTrue(user.email_verified)
        self.assertEqual(order.user, user)

    def test_private_access_link(self):
        from django.test import Client

        from .access import access_url, make_token

        _r, order = self.checkout()
        stranger = Client()
        self.assertEqual(stranger.get(reverse("orders:detail", args=[order.number])).status_code, 404)
        link = access_url(None, order)
        response = stranger.get(link)
        self.assertRedirects(response, reverse("orders:detail", args=[order.number]))
        detail = stranger.get(reverse("orders:detail", args=[order.number]))
        self.assertTemplateUsed(detail, "orders/guest_base.html")
        self.assertContains(detail, "Create account")
        # Tampered / mismatched tokens are refused
        _r, order2 = self.checkout()
        fresh = Client()
        bad = fresh.get(reverse("orders:access", args=[order2.number, make_token(order)]))
        self.assertRedirects(bad, reverse("orders:track"))
        self.assertEqual(fresh.get(reverse("orders:detail", args=[order2.number])).status_code, 404)
        self.assertRedirects(fresh.get(reverse("orders:access", args=[order.number, "nope"])), reverse("orders:track"))

    def test_confirmation_email_and_success_page_include_private_link(self):
        from django.core import mail

        _r, order = self.checkout()
        confirmation = next(m for m in mail.outbox if order.number in m.subject)
        self.assertIn(f"/orders/{order.number}/access/", confirmation.body)
        page = self.client.get(reverse("orders:success", args=[order.number]))
        self.assertContains(page, "Your private order link")
        self.assertContains(page, "?email=guest%40example.com")

    def test_tracking_remembers_order_and_offers_account(self):
        from django.test import Client

        _r, order = self.checkout()
        visitor = Client()
        response = visitor.get(reverse("orders:track"), {"number": order.number, "email": "GUEST@example.com"})
        self.assertContains(response, "Create account")
        self.assertContains(response, reverse("accounts:signup") + "?email=guest%40example.com")
        self.assertEqual(visitor.get(reverse("orders:detail", args=[order.number])).status_code, 200)

    def test_owner_sees_account_layout(self):
        user = self.User.objects.create_user(email="m@example.com", password="pw-123456")
        self.client.force_login(user)
        _r, order = self.checkout()
        response = self.client.get(reverse("orders:detail", args=[order.number]))
        self.assertTemplateUsed(response, "accounts/account_base.html")

    def test_status_change_notifies_and_emails(self):
        from django.core import mail

        user = self.User.objects.create_user(email="m@example.com", password="pw-123456")
        self.client.force_login(user)
        _r, order = self.checkout(email="m@example.com")
        mail.outbox.clear()
        before = user.notifications.count()
        order.status = Order.Status.SHIPPED
        order.tracking_number = "BLR123"
        order.save()
        self.assertEqual(user.notifications.count(), before + 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Shipped", mail.outbox[0].subject)
        self.assertIn("BLR123", mail.outbox[0].body)
        order.save()  # no status change → nothing new
        self.assertEqual(len(mail.outbox), 1)

    def test_guest_status_email_uses_private_link(self):
        from django.core import mail

        _r, order = self.checkout()
        mail.outbox.clear()
        order.status = Order.Status.CONFIRMED
        order.save()
        self.assertIn(f"/orders/{order.number}/access/", mail.outbox[0].body)
