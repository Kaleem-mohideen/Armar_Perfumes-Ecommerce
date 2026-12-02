from django.contrib import messages
from django.core.cache import cache
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_POST

from cart.cart import Cart
from cart.views import _cart_payload
from core.templatetags.core_tags import currency
from core.utils import is_ajax

from .models import Combo


def combo_list(request):
    combos = [c for c in Combo.objects.live().with_items() if c.item_list]
    return render(request, "offers/combo_list.html", {"combos": combos})


@require_GET
def product_combos(request, product_id):
    """Lazy-loaded on the product page: combos containing this fragrance."""
    combos = [c for c in Combo.objects.live().filter(items__variant__product_id=product_id).distinct().with_items() if c.is_available]
    return render(request, "offers/partials/_combo_list.html", {"combos": combos, "highlight": product_id})


def featured_combos():
    """Cached for the homepage (cleared when combos change)."""
    def build():
        return [c for c in Combo.objects.live().filter(is_featured=True).with_items()[:4] if c.is_available]

    return cache.get_or_set("offers:featured", build, 300)


@require_POST
def add_combo(request, slug):
    combo = get_object_or_404(Combo.objects.live().with_items(), slug=slug)
    cart = Cart(request)
    if not combo.is_available:
        msg, ok = _("Sorry, part of this combo is currently sold out."), False
    else:
        for item in combo.item_list:
            have = cart.quantity_of(item.variant_id)
            if have < item.quantity:
                cart.add(item.variant, item.quantity - have)
        msg, ok = _("%(name)s added — you save %(amount)s.") % {"name": combo.name, "amount": currency(combo.savings)}, True
    if is_ajax(request):
        return _cart_payload(request, cart, msg, ok=ok, status=200 if ok else 400)
    (messages.success if ok else messages.error)(request, msg)
    return redirect("cart:detail")
