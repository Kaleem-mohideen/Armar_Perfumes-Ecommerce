from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_POST

from catalog.models import Product
from core.utils import is_ajax
from notifications.models import Notification
from notifications.services import notify

from . import media as media_rules
from .eligibility import gate_message, purchased
from .forms import ReviewForm
from .models import Review, ReviewMedia


def _reply(request, product, ok, message, level=None, errors=None, status=200):
    """JSON for the AJAX form, a flash message + redirect for the no-JS fallback."""
    if is_ajax(request):
        payload = {"ok": ok, "message": message, "redirect": f"{product.get_absolute_url()}#reviews"}
        if errors:
            payload["errors"] = errors
        return JsonResponse(payload, status=status)
    getattr(messages, level or ("success" if ok else "error"))(request, message)
    return redirect(f"{product.get_absolute_url()}#reviews")


@login_required
@require_POST
def submit_review(request, slug):
    product = get_object_or_404(Product.objects.active().only("pk", "slug", "name"), slug=slug)

    # Refuse oversized uploads before Django reads them into temp files.
    try:
        length = int(request.META.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = 0
    if length > media_rules.MAX_REQUEST_BYTES:
        return _reply(request, product, False, _("Those files are too large together. Please attach fewer or "
                                                 "smaller photos."), status=413)

    if not purchased(request.user, product):
        return _reply(request, product, False, gate_message(request.user), status=403)

    instance = Review.objects.filter(product=product, user=request.user).prefetch_related("media").first()
    form = ReviewForm(request.POST, request.FILES, instance=instance, user=request.user)
    if not form.is_valid():
        errors = {field: [e["message"] for e in errs] for field, errs in form.errors.get_json_data().items()}
        first = next(iter(errors.values()))[0] if errors else _("Please check your review.")
        return _reply(request, product, False, first, errors=errors, status=400)

    if form.unchanged:
        return _reply(request, product, True, _("No changes to save — your review is up to date."), level="info")

    created = instance is None
    try:
        with transaction.atomic():
            review = form.save(commit=False)
            review.product = product
            review.user = request.user
            review.is_verified_purchase = True
            review.save()
            form.save_media(review)
    except IntegrityError:
        # A double-click raced the first submission: the review already exists.
        return _reply(request, product, True, _("Your review is already saved."), level="info")

    if created:
        notify(request.user, _("Thanks for reviewing %(name)s") % {"name": product.name},
               _("Your review is live and helps others find their signature scent."),
               url=f"{product.get_absolute_url()}#reviews", kind=Notification.Kind.REVIEW)
    message = _("Thank you — your review has been published.") if created else _("Your review has been updated.")
    return _reply(request, product, True, message)


@login_required
@require_POST
def delete_review(request, slug):
    product = get_object_or_404(Product.objects.only("pk", "slug", "name"), slug=slug)
    review = get_object_or_404(Review, product=product, user=request.user)
    review.delete()  # media files are removed by the post_delete signal
    return _reply(request, product, True, _("Your review has been deleted."), level="info")


REVIEW_SORTS = {"recent": ("-created_at",), "top": ("-rating", "-created_at"), "low": ("rating", "-created_at")}
PER_PAGE = 6


@require_GET
def review_list(request, slug):
    """GET ?sort=recent|top|low&page=2 — used by "Sort" and "Load more" on the product page (AJAX)."""
    product = get_object_or_404(Product.objects.active().only("pk", "slug", "name"), slug=slug)
    sort = request.GET.get("sort", "recent")
    ordering = REVIEW_SORTS.get(sort, REVIEW_SORTS["recent"])
    reviews = approved_reviews(product).order_by(*ordering)
    with_media = request.GET.get("media") == "1"
    if with_media:
        reviews = reviews.filter(media__isnull=False).distinct()
    page = Paginator(reviews, PER_PAGE).get_page(request.GET.get("page"))
    return render(request, "reviews/partials/_review_items.html", {
        "reviews": page.object_list, "page_obj": page, "product": product, "sort": sort, "with_media": with_media,
    })


def approved_reviews(product):
    """Published reviews with their author and photos/videos (2 queries per page)."""
    return (product.reviews.filter(is_approved=True).select_related("user")
            .prefetch_related(Prefetch("media", queryset=ReviewMedia.objects.order_by("display_order", "id"))))
