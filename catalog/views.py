from django.core.paginator import Paginator
from django.db.models import Count, Prefetch
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils.text import slugify
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET

from core.templatetags.core_tags import currency
from core.utils import is_ajax

from .filters import ProductFilter, search_products
from .models import Category, Product, ProductMedia, ProductNote, ProductVariant
from .recommendations import QUIZ, recommend
from .related import similar_products

PAGE_SIZE = 12
REVIEWS_PER_PAGE = 6


def product_list(request, category_slug=None):
    category = None
    if category_slug:
        category = get_object_or_404(Category.objects.active(), slug=category_slug)

    product_filter = ProductFilter(request.GET, category=category)
    paginator = Paginator(product_filter.qs, PAGE_SIZE)
    page_obj = paginator.get_page(request.GET.get("page"))
    context = {"category": category, "filter": product_filter, "page_obj": page_obj, "products": page_obj.object_list}

    if is_ajax(request):
        # Only the results area is swapped by shop.js: no sidebar facets, no category strip.
        return render(request, "catalog/partials/_results.html", context)

    crumbs = [(_("Shop"), reverse("catalog:product_list"))]
    if category:
        crumbs.append((category.name, None))
    context.update({
        "crumbs_category": crumbs,
        "banner_image": category.image.url if category and category.image else static("img/hero/hero-showroom.jpg"),
        "categories": Category.objects.active().with_product_count().only("name", "slug"),
    })
    return render(request, "catalog/product_list.html", context)


def _detail_queryset():
    """Everything the product page needs, in 4 queries (product + 3 prefetches)."""
    return (
        Product.objects.active()
        .with_listing_data()
        .select_related("category")
        .prefetch_related(
            "media",
            Prefetch("variants", queryset=ProductVariant.objects.filter(is_active=True)),
            Prefetch("product_notes", queryset=ProductNote.objects.select_related("note__family")),
        )
    )


def _selected_variant(product, request):
    """?size=6-ml or ?variant=<id> preselects a size (shareable product links)."""
    variants = product.active_variants
    wanted_id, wanted_size = request.GET.get("variant"), request.GET.get("size")
    for variant in variants:
        if (wanted_id and str(variant.pk) == wanted_id) or (wanted_size and slugify(variant.label) == wanted_size):
            return variant
    return product.default_variant


def product_detail(request, slug):
    product = get_object_or_404(_detail_queryset(), slug=slug)

    # Star breakdown in one grouped query instead of loading every review.
    counts = dict(product.reviews.filter(is_approved=True).values_list("rating").annotate(n=Count("pk")).order_by())
    rating_breakdown = {star: counts.get(star, 0) for star in range(5, 0, -1)}
    from reviews.eligibility import gate_message, purchased
    from reviews.forms import ReviewForm
    from reviews.models import ReviewMedia
    from reviews.views import approved_reviews

    reviews = list(approved_reviews(product)[:REVIEWS_PER_PAGE])
    # Customer photos & videos strip (one query)
    review_gallery = list(
        ReviewMedia.objects.filter(review__product=product, review__is_approved=True)
        .select_related("review__user").order_by("-review__created_at", "display_order")[:12]
    )

    user_review, can_review = None, False
    if request.user.is_authenticated:
        user_review = product.reviews.filter(user=request.user).prefetch_related("media").first()
        can_review = purchased(request.user, product)

    context = {
        "crumbs": [
            (_("Shop"), reverse("catalog:product_list")),
            (product.category.name, product.category.get_absolute_url()),
            (product.name, None),
        ],
        "product": product,
        "variants": product.active_variants,
        "selected_variant": _selected_variant(product, request),
        "reviews": reviews,
        "reviews_has_more": product.review_count > len(reviews),
        "rating_breakdown": rating_breakdown,
        "review_form": ReviewForm(instance=user_review, user=request.user) if can_review else None,
        "user_review": user_review,
        "can_review": can_review,
        "review_gate_message": "" if can_review else gate_message(request.user),
        "review_gallery": review_gallery,
    }
    return render(request, "catalog/product_detail.html", context)


@require_GET
def related_products(request, slug):
    """Lazy-loaded (AJAX) when the visitor scrolls near the section."""
    product = get_object_or_404(Product.objects.active().only("pk"), slug=slug)
    # Ranked by shared fragrance notes, then collection — see catalog/related.py
    return render(request, "catalog/partials/_card_list.html", {"products": similar_products([product.pk])})


STRIPS = {
    "bestsellers": lambda qs: qs.filter(is_bestseller=True),
    "new": lambda qs: qs.order_by("-created_at"),
    "featured": lambda qs: qs.filter(is_featured=True),
}


@require_GET
def product_strip(request):
    """Homepage tabs: only the first tab is rendered server-side; others load on demand (?kind=new)."""
    kind = request.GET.get("kind", "bestsellers")
    if kind not in STRIPS:
        raise Http404
    products = STRIPS[kind](Product.objects.for_listing())[:8]
    return render(request, "catalog/partials/_card_list.html", {"products": products})


@require_GET
def quick_view(request, slug):
    product = get_object_or_404(Product.objects.for_listing(), slug=slug)
    return render(request, "catalog/partials/_quick_view.html", {
        "product": product,
        "variants": product.active_variants,
        "selected_variant": product.default_variant,
    })


@require_GET
def search_suggest(request):
    """Live search used by the search overlay — a slim query (no ratings/stock annotations)."""
    query = request.GET.get("q", "").strip()
    if len(query) < 2:
        return JsonResponse({"results": [], "categories": []})
    products = (
        search_products(Product.objects.active(), query)
        .with_min_price()
        .select_related("category")
        .only("name", "slug", "scent_profile", "category__name", "category__slug")
        .prefetch_related(
            Prefetch("media", queryset=ProductMedia.objects.filter(media_type=ProductMedia.MediaType.IMAGE)),
            Prefetch("product_notes", queryset=ProductNote.objects.select_related("note__family")),
        )
        .order_by("-is_bestseller", "name")[:6]
    )
    categories = Category.objects.active().filter(name__icontains=query).only("name", "slug")[:3]
    return JsonResponse({
        "query": query,
        "results": [
            {
                "name": p.name,
                "url": p.get_absolute_url(),
                "category": p.category.name,
                "price": currency(p.price_from),
                "notes": ", ".join(p.key_note_names),
                "note_icons": [n.icon_url for n in p.key_notes],
                "image": p.primary_image.image.url if p.primary_image else "",
                "color": p.palette["liquid"],
            }
            for p in products
        ],
        "categories": [{"name": c.name, "url": c.get_absolute_url()} for c in categories],
    })


@require_GET
def recently_viewed(request):
    """Render product cards for ids stored in the visitor's localStorage."""
    ids = [int(i) for i in request.GET.get("ids", "").split(",") if i.isdigit()][:8]
    exclude = request.GET.get("exclude")
    ids = [i for i in ids if str(i) != exclude]
    products_by_id = {p.pk: p for p in Product.objects.for_listing().filter(pk__in=ids)} if ids else {}
    products = [products_by_id[i] for i in ids if i in products_by_id]
    return render(request, "catalog/partials/_card_list.html", {"products": products})


def scent_finder(request):
    return render(request, "catalog/scent_finder.html", {"quiz": QUIZ})


@require_GET
def scent_finder_results(request):
    answers = {step["key"]: request.GET.get(step["key"], "") for step in QUIZ}
    family, products = recommend(answers)
    family_info = next((f for f in Product.scent_family_guide() if f["value"] == family), None)
    context = {"family": family_info, "products": products, "answers": answers, "quiz": QUIZ}
    template = "catalog/partials/_finder_results.html" if is_ajax(request) else "catalog/scent_finder.html"
    return render(request, template, context)
