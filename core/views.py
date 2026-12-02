from django.contrib import messages
from django.core.cache import cache
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from catalog.models import Category, Product

from .forms import ContactForm, NewsletterForm
from .hero import hero_slides
from offers.views import featured_combos
from .utils import is_ajax, safe_next_url


def _home_collections():
    """Collections strip for the homepage (cached; cleared when the catalogue changes)."""
    def build():
        families = Product.scent_family_guide()
        categories = list(Category.objects.active().with_product_count().defer("description")[:6])
        for index, category in enumerate(categories):  # artwork for categories without an image
            category.palette = families[index % len(families)]["palette"]
            category.shape = index % 3
        return categories

    return cache.get_or_set("home:collections", build, 600)


def home(request):
    categories = _home_collections()
    shop_url = reverse("catalog:product_list")
    gift = next((c for c in categories if c.slug == "gift-sets"), None)
    context = {
        "hero_slides": hero_slides(),
        "categories": categories,
        "scent_families": Product.scent_family_guide(),
        # Only the first tab is rendered; "New arrivals" / "Editor's picks" load on demand (AJAX).
        "bestsellers": Product.objects.for_listing().filter(is_bestseller=True)[:8],
        "combos": featured_combos(),
        "discovery_url": gift.get_absolute_url() if gift else f"{shop_url}?q=discovery",
        "gifting_url": f"{shop_url}?bestseller=1",
    }
    return render(request, "core/home.html", context)


def about(request):
    return render(request, "core/about.html")


def faq(request):
    return render(request, "core/faq.html")


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, _("Thank you — our fragrance concierge will reply within 24 hours."))
        return redirect("core:contact")
    return render(request, "core/contact.html", {"form": form})


@require_POST
def newsletter_subscribe(request):
    form = NewsletterForm(request.POST)
    if form.is_valid():
        _subscriber, created = form.save(source=request.POST.get("source", "footer"))
        msg = (
            _("Welcome to the inner circle. Look out for our next letter.")
            if created
            else _("You're already on our list — thank you!")
        )
        if is_ajax(request):
            return JsonResponse({"ok": True, "message": msg})
        messages.success(request, msg)
    else:
        msg = _("Please enter a valid email address.")
        if is_ajax(request):
            return JsonResponse({"ok": False, "message": msg, "errors": form.errors}, status=400)
        messages.error(request, msg)
    return redirect(safe_next_url(request, "/"))


@staff_member_required
def styleguide(request):
    """Living style guide of the reusable components (staff only)."""
    from catalog.models import Note, NoteFamily

    return render(request, "core/styleguide.html", {
        "demo_form": ContactForm(),
        "demo_products": Product.objects.for_listing()[:4],
        "demo_notes": Note.objects.select_related("family")[:16],
        "demo_families": NoteFamily.objects.all(),
    })


def page_not_found(request, exception=None):
    return render(request, "404.html", status=404)


def server_error(request):
    return render(request, "500.html", status=500)
