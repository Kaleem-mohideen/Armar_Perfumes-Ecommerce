from django.test import TestCase
from django.urls import reverse

from .models import ContactMessage, NewsletterSubscriber
from .templatetags.core_tags import currency

AJAX = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


class CoreTests(TestCase):
    def test_currency_filter(self):
        self.assertEqual(currency(1299), "₹1,299")
        self.assertEqual(currency("1299.5"), "₹1,299.50")
        self.assertEqual(currency(None), "")

    def test_newsletter_subscribe_ajax(self):
        response = self.client.post(reverse("core:newsletter_subscribe"), {"email": "Hi@Example.com"}, **AJAX)
        self.assertTrue(response.json()["ok"])
        self.assertTrue(NewsletterSubscriber.objects.filter(email="hi@example.com").exists())
        bad = self.client.post(reverse("core:newsletter_subscribe"), {"email": "nope"}, **AJAX)
        self.assertEqual(bad.status_code, 400)

    def test_contact_form(self):
        response = self.client.post(reverse("core:contact"), {
            "name": "Fatima", "email": "f@example.com", "topic": "product", "message": "Which oud for a wedding?",
        })
        self.assertRedirects(response, reverse("core:contact"))
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_static_pages(self):
        for name in ["core:about", "core:faq", "core:contact"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_styleguide_is_staff_only(self):
        self.assertEqual(self.client.get(reverse("core:styleguide")).status_code, 302)


class HeroSlideTests(TestCase):
    def setUp(self):
        from core.testing import make_product

        self.product, _ = make_product()
        self.category = self.product.category

    def _slide(self, **kwargs):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from .models import HeroSlide

        return HeroSlide(title="Rare oud", image=SimpleUploadedFile("h.jpg", b"x", content_type="image/jpeg"), **kwargs)

    def test_links_resolve_to_django_urls(self):
        from .models import HeroSlide

        self.assertEqual(self._slide(link_type=HeroSlide.LinkType.CATEGORY, category=self.category).get_url(),
                         self.category.get_absolute_url())
        self.assertEqual(self._slide(link_type=HeroSlide.LinkType.PRODUCT, product=self.product).get_url(),
                         self.product.get_absolute_url())
        self.assertEqual(self._slide(link_type=HeroSlide.LinkType.BESTSELLERS).get_url(),
                         reverse("catalog:product_list") + "?bestseller=1")
        self.assertEqual(self._slide(link_type=HeroSlide.LinkType.SCENT_FINDER).get_url(), reverse("catalog:scent_finder"))

    def test_custom_path_must_exist(self):
        from django.core.exceptions import ValidationError

        from .models import HeroSlide

        self._slide(link_type=HeroSlide.LinkType.CUSTOM, custom_path="/shop/?scent=woody").clean()
        with self.assertRaises(ValidationError):
            self._slide(link_type=HeroSlide.LinkType.CUSTOM, custom_path="/does-not-exist/").clean()
        with self.assertRaises(ValidationError):
            self._slide(link_type=HeroSlide.LinkType.CUSTOM, custom_path="https://example.com").clean()
        with self.assertRaises(ValidationError):
            self._slide(link_type=HeroSlide.LinkType.CATEGORY).clean()

    def test_homepage_falls_back_to_default_slides(self):
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "hero-slider")
        self.assertEqual(len(response.context["hero_slides"]), 3)
        self.assertContains(response, "Shop now")


class NavigationTests(TestCase):
    def test_bestselling_categories_rank_by_units_sold(self):
        from django.core.cache import cache

        from catalog.models import Category
        from catalog.navigation import bestselling_categories
        from core.testing import make_product
        from orders.models import Order, OrderItem

        cache.clear()
        quiet, _ = make_product("Quiet Musk", category=Category.objects.create(name="Fresh"), sku="Q1")
        popular, variant = make_product("Popular Oud", category=Category.objects.create(name="Oud"), sku="P1")
        order = Order.objects.create(email="a@example.com", phone_number="+91 98765 43210", full_name="A",
                                     line1="1", city="X", state="Y", postal_code="1")
        OrderItem.objects.create(order=order, product=popular, variant=variant, product_name="Popular Oud",
                                 variant_label="6 ml", unit_price=100, quantity=5)
        ranked = bestselling_categories()
        self.assertEqual(ranked[0]["name"], "Oud")
        self.assertEqual(ranked[0]["rank"], 1)


class InternalLinkTests(TestCase):
    """Every internal link on the main pages must resolve to a working Django view."""

    def setUp(self):
        from django.core.management import call_command

        call_command("seed_store", "--no-images", stdout=open("/dev/null", "w"))

    def test_no_broken_internal_links(self):
        import re

        from catalog.models import Category, Product

        pages = [reverse("core:home"), reverse("catalog:product_list"), reverse("core:about"),
                 Product.objects.first().get_absolute_url(), Category.objects.first().get_absolute_url()]
        seen, broken = set(), []
        for page in pages:
            html = self.client.get(page).content.decode()
            for href in re.findall(r'href="(/[^"#]*)', html):
                href = href.replace("&amp;", "&")
                if href in seen or href.startswith(("/static/", "/media/", "/admin/")):
                    continue
                seen.add(href)
                status = self.client.get(href).status_code
                if status not in (200, 302):
                    broken.append((page, href, status))
        self.assertGreater(len(seen), 40)
        self.assertEqual(broken, [])


class IndianAddressTests(TestCase):
    def test_pin_to_state(self):
        from .india import state_for_pin

        self.assertEqual(state_for_pin("400001"), "Maharashtra")
        self.assertEqual(state_for_pin("403001"), "Goa")
        self.assertEqual(state_for_pin("605001"), "Puducherry")
        self.assertEqual(state_for_pin("012345"), "")

    def test_address_form_lists_every_state_and_validates_pin(self):
        from accounts.forms import AddressForm

        from .india import ALL_REGIONS

        form = AddressForm(data={"full_name": "A", "phone_number": "+91 98765 43210", "line1": "1", "city": "Pune",
                                 "state": "Maharashtra", "postal_code": "41100", "address_type": "home"})
        html = str(form["state"])
        for region in ALL_REGIONS:
            self.assertIn(region, html)
        self.assertFalse(form.is_valid())
        self.assertIn("postal_code", form.errors)
        bad_state = AddressForm(data={**form.data, "postal_code": "411001", "state": "Atlantis"})
        self.assertIn("state", bad_state.errors)
