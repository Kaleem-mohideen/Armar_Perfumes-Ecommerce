from django.conf import settings
from django.urls import reverse
from django.utils.translation import gettext as _

from django.utils.functional import SimpleLazyObject

from catalog.models import DEFAULT_PALETTE, Category, Product
from catalog.navigation import bestselling_categories, spotlight_product


def _js_config():
    """URLs and UI strings for static/js — rendered with |json_script (safe escaping)."""
    return {
        "searchUrl": reverse("catalog:search_suggest"),
        "recentUrl": reverse("catalog:recently_viewed"),
        "shopUrl": reverse("catalog:product_list"),
        "wishlistUrl": reverse("wishlist:detail"),
        "cartUrl": reverse("cart:detail"),
        "cartDrawerUrl": reverse("cart:drawer"),
        "i18n": {
            "error": _("Something went wrong. Please try again."),
            "noResults": _("No fragrances match"),
            "viewAll": _("View all results"),
            "products": _("Fragrances"),
            "categories": _("Collections"),
            "copied": _("Copied to clipboard"),
            "show": _("Show password"),
            "hide": _("Hide password"),
            "weak": _("Weak"),
            "fair": _("Fair"),
            "good": _("Good"),
            "strong": _("Strong"),
            "inStock": _("In stock — ready to ship"),
            "lowStock": _("Only %s left — order soon"),
            "soldOut": _("Sold out"),
            "addToBag": _("Add to bag"),
            "viewWishlist": _("View wishlist"),
            "viewBag": _("View bag"),
            "showResults": _("Show %s results"),
            "showResult": _("Show 1 result"),
            # Toast titles
            "titleSuccess": _("Done"),
            "titleError": _("Something's not right"),
            "titleWarning": _("Heads up"),
            "titleInfo": _("Note"),
            # Connectivity
            "offline": _("You're offline. We'll keep your bag safe — reconnect to continue."),
            "offlineTitle": _("No connection"),
            "online": _("You're back online."),
            # Forms
            "fixErrors": _("Please fix the highlighted fields."),
            "required": _("This field is required."),
            "invalidEmail": _("Enter a valid email address, e.g. name@example.com."),
            "tooShort": _("Please enter at least %s characters."),
            "passwordMismatch": _("The two passwords don't match."),
            "invalidPin": _("Enter a valid 6-digit PIN code."),
            "invalidPhone": _("Enter a valid phone number, e.g. +91 98765 43210."),
            # Confirm dialog
            "confirmTitle": _("Are you sure?"),
            "confirmOk": _("Yes, continue"),
            "cancel": _("Cancel"),
            # Reviews & uploads
            "uploading": _("Uploading… %s%"),
            "processing": _("Processing your photos…"),
            "fileType": _("“%s” isn't a supported photo or video."),
            "fileTooBig": _("“%s” is too large."),
            "tooManyFiles": _("You can attach up to %s files."),
            "oneVideo": _("Only one video per review, please."),
            "remove": _("Remove"),
            "charsLeft": _("%s characters left"),
            "charsMore": _("%s more characters needed"),
            "allRead": _("All caught up — notifications marked as read."),
        },
    }


def store(request):
    """Global store data available in every template."""
    return {
        "STORE": settings.STORE,
        "BRAND_PALETTE": DEFAULT_PALETTE,
        # Evaluated at most once per request, and only if a template actually uses it.
        "nav_categories": SimpleLazyObject(
            lambda: list(Category.objects.filter(is_active=True).only("name", "slug", "image", "tagline")[:8])
        ),
        "nav_scent_profiles": Product.ScentProfile.choices,
        "nav_scent_families": Product.scent_family_guide,
        "menu_bestselling": SimpleLazyObject(bestselling_categories),
        "menu_spotlight": SimpleLazyObject(lambda: spotlight_product() or {}),
        "js_config": _js_config(),
    }
