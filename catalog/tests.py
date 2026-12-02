from django.http import QueryDict
from django.test import TestCase
from django.urls import reverse

from core.testing import make_product

from .filters import ProductFilter
from .models import Product

AJAX = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


class CatalogTests(TestCase):
    def setUp(self):
        self.oud, _ = make_product("Royal Oud", price="1500", notes={"top": ["Saffron"], "heart": [("Oud", 5)]})
        self.rose, _ = make_product("Taifi Rose", price="900", scent_profile="floral", gender="women")

    def test_slug_is_unique(self):
        duplicate, _ = make_product("Royal Oud", sku="OTHER")
        self.assertEqual(duplicate.slug, "royal-oud-2")

    def test_listing_annotations(self):
        product = Product.objects.for_listing().get(pk=self.oud.pk)
        self.assertEqual(product.min_price, 1500)
        self.assertEqual(product.total_stock, 10)
        self.assertEqual(product.review_count, 0)

    def test_filters_and_search(self):
        self.assertEqual(list(ProductFilter(QueryDict("scent=floral")).qs), [self.rose])
        self.assertEqual(list(ProductFilter(QueryDict("q=saffron")).qs), [self.oud])  # searches notes
        self.assertEqual(list(ProductFilter(QueryDict("price_max=1000")).qs), [self.rose])
        self.assertEqual(list(ProductFilter(QueryDict("note=oud")).qs), [self.oud])
        ordered = list(ProductFilter(QueryDict("sort=price_asc")).qs)
        self.assertEqual(ordered, [self.rose, self.oud])

    def test_pages_render(self):
        for url in [reverse("core:home"), reverse("catalog:product_list"), self.oud.get_absolute_url(),
                    reverse("catalog:category", args=[self.oud.category.slug]), reverse("catalog:scent_finder")]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_ajax_partials(self):
        response = self.client.get(reverse("catalog:product_list") + "?scent=woody", **AJAX)
        self.assertContains(response, "Royal Oud")
        self.assertNotContains(response, "<html")
        suggest = self.client.get(reverse("catalog:search_suggest"), {"q": "rose"}).json()
        self.assertEqual(suggest["results"][0]["name"], "Taifi Rose")

    def test_scent_finder_recommends_matching_family(self):
        response = self.client.get(reverse("catalog:scent_finder_results"),
                                   {"wearer": "women", "moment": "garden", "occasion": "daily", "intensity": "soft"}, **AJAX)
        self.assertEqual(response.context["products"][0], self.rose)


class QueryBudgetTests(TestCase):
    """Guards against N+1 queries and unnecessary data loading. Budgets are for an anonymous visitor."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command

        call_command("seed_store", "--no-images", stdout=open("/dev/null", "w"))

    def setUp(self):
        from django.core.cache import cache

        cache.clear()
        self.product = Product.objects.get(slug="royal-oud")
        self.client.get(reverse("core:home"))  # warm the menu / hero caches

    def assertMaxQueries(self, limit, url, **headers):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as ctx:
            response = self.client.get(url, **headers)
        self.assertEqual(response.status_code, 200, url)
        self.assertLessEqual(len(ctx.captured_queries), limit,
                             f"{url} used {len(ctx.captured_queries)} queries:\n" + "\n".join(q["sql"][:160] for q in ctx.captured_queries))
        return len(ctx.captured_queries)

    def test_page_budgets(self):
        self.assertMaxQueries(6, reverse("core:home"))
        self.assertMaxQueries(10, reverse("catalog:product_list"))
        self.assertMaxQueries(10, reverse("catalog:product_list") + "?scent=woody&note=oud&season=winter&sort=price_asc")
        self.assertMaxQueries(9, self.product.get_absolute_url())  # +1 review photos, +1 customer gallery
        self.assertMaxQueries(10, reverse("cart:detail"))

    def test_ajax_budgets(self):
        self.assertMaxQueries(5, reverse("catalog:product_list") + "?scent=woody", **AJAX)   # no facets on swaps
        self.assertMaxQueries(5, reverse("catalog:product_list") + "?scent=woody&page=1", **AJAX)
        self.assertMaxQueries(4, reverse("catalog:quick_view", args=[self.product.slug]))
        self.assertMaxQueries(4, reverse("catalog:search_suggest") + "?q=oud")
        self.assertMaxQueries(4, reverse("catalog:strip") + "?kind=new", **AJAX)
        self.assertMaxQueries(6, reverse("catalog:related", args=[self.product.slug]), **AJAX)  # +1: base notes for similarity
        self.assertMaxQueries(4, reverse("catalog:scent_finder_results") + "?wearer=men&moment=fireside&occasion=evening&intensity=bold", **AJAX)
        self.assertMaxQueries(4, reverse("reviews:list", args=[self.product.slug]) + "?sort=top&page=1", **AJAX)  # +1 photos

    def test_query_count_does_not_grow_with_catalogue_size(self):
        url = reverse("catalog:product_list")
        before = self.assertMaxQueries(10, url)
        category = self.product.category
        for i in range(15):
            make_product(f"Extra Attar {i}", sku=f"EXTRA-{i}", category=category,
                         notes={"top": ["Bergamot"], "heart": ["Rose"], "base": ["Musk"]})
        self.client.get(url)  # adding products invalidates the menu cache once — re-warm it
        self.assertEqual(self.assertMaxQueries(10, url), before)

    def test_ordinary_pages_do_not_load_the_bag(self):
        variant = self.product.variants.first()
        self.client.post(reverse("cart:add"), {"variant_id": variant.pk})
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as ctx:
            self.client.get(reverse("core:about"))
        self.assertFalse(any("catalog_productvariant" in q["sql"] for q in ctx.captured_queries),
                         "The bag drawer should be fetched on demand, not on every page")


class SimilarProductsTests(TestCase):
    def test_ranks_by_shared_notes(self):
        from .related import similar_products

        base, _ = make_product("Base", sku="B", notes={"heart": ["Oud", "Rose"], "base": ["Amber"]})
        close, _ = make_product("Close", sku="C", category=None, notes={"heart": ["Oud"], "base": ["Amber"]})
        far, _ = make_product("Far", sku="F", notes={"top": ["Lemon"]})
        ranked = similar_products([base.pk])
        self.assertEqual(ranked[0], close)
        self.assertEqual(ranked[0].shared_names, ["Oud", "Amber"])
        self.assertNotIn(base, ranked)
