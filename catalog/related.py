"""
"You may also love" — products ranked by how many fragrance notes they share
with the given products, then by collection. One query (+ card prefetches).
"""
from django.db.models import Case, Count, IntegerField, Q, Value, When

from .models import Product, ProductNote


def similar_products(product_ids, limit=8, exclude=()):
    product_ids = [pk for pk in product_ids if pk]
    if not product_ids:
        return []
    base = list(ProductNote.objects.filter(product_id__in=product_ids).values_list("note_id", "product__category_id"))
    note_ids = {n for n, _c in base}
    category_ids = {c for _n, c in base} or set(
        Product.objects.filter(pk__in=product_ids).values_list("category_id", flat=True))
    products = list(
        Product.objects.for_listing()
        .exclude(pk__in=set(product_ids) | set(exclude))
        .annotate(
            shared=Count("product_notes", filter=Q(product_notes__note_id__in=note_ids), distinct=True),
            same_collection=Case(When(category_id__in=category_ids, then=Value(1)), default=Value(0), output_field=IntegerField()),
        )
        .filter(Q(shared__gt=0) | Q(category_id__in=category_ids))
        .order_by("-shared", "-same_collection", "-is_bestseller", "name")[:limit]
    )
    for product in products:  # "Shares Oud, Amber" — from the prefetched notes, no extra query
        names = []
        for pn in product.layered_notes:
            if pn.note_id in note_ids and pn.note.name not in names:
                names.append(pn.note.name)
        product.shared_names = names[:2]
    return products
