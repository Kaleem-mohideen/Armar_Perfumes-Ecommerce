"""
Data for the slide-out site menu: best-selling collections and a spotlight
product. Cached briefly because the menu is rendered on every page.
"""
from django.core.cache import cache
from django.db.models import Count, IntegerField, OuterRef, Q, Subquery, Sum
from django.db.models.functions import Coalesce

from .models import Category, Product

CACHE_SECONDS = 600


def _units_sold(category_or_product_field):
    from orders.models import Order, OrderItem

    return Coalesce(
        Subquery(
            OrderItem.objects.filter(**{category_or_product_field: OuterRef("pk")})
            .exclude(order__status=Order.Status.CANCELLED)
            .values(category_or_product_field)
            .annotate(total=Sum("quantity"))
            .values("total")[:1],
            output_field=IntegerField(),
        ),
        0,
    )


def bestselling_categories(limit=4):
    """Collections ranked by units sold, then by how many bestsellers they hold."""
    def build():
        categories = (
            Category.objects.active()
            .annotate(
                units_sold=_units_sold("product__category"),
                bestseller_count=Count("products", filter=Q(products__is_active=True, products__is_bestseller=True), distinct=True),
                product_count=Count("products", filter=Q(products__is_active=True), distinct=True),
            )
            .filter(product_count__gt=0)
            .order_by("-units_sold", "-bestseller_count", "display_order")[:limit]
        )
        return [
            {
                "name": c.name,
                "url": c.get_absolute_url(),
                "tagline": c.tagline,
                "image": c.image.url if c.image else "",
                "count": c.product_count,
                "rank": index + 1,
            }
            for index, c in enumerate(categories)
        ]

    return cache.get_or_set("nav:bestselling-categories", build, CACHE_SECONDS)


def spotlight_product():
    """The best-selling product (by units), falling back to the first bestseller."""
    def build():
        product = (
            Product.objects.for_listing()
            .annotate(units_sold=_units_sold("product"))
            .order_by("-units_sold", "-is_bestseller", "-is_featured")
            .first()
        )
        if not product:
            return None
        image = product.primary_image
        return {
            "name": product.name,
            "url": product.get_absolute_url(),
            "price": product.price_from,
            "notes": " · ".join(product.key_note_names),
            "image": image.image.url if image else "",
        }

    return cache.get_or_set("nav:spotlight-product", build, CACHE_SECONDS)


def clear_navigation_cache(*args, **kwargs):
    cache.delete_many(["nav:bestselling-categories", "nav:spotlight-product"])
