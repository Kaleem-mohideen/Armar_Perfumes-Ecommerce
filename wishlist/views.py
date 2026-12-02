from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_POST

from catalog.models import Product
from core.utils import is_ajax, safe_next_url

from .wishlist import Wishlist


def wishlist_detail(request):
    wishlist = Wishlist(request)
    ids = wishlist.product_ids
    products = Product.objects.for_listing().filter(pk__in=ids) if ids else Product.objects.none()
    from catalog.related import similar_products

    return render(request, "wishlist/wishlist_detail.html", {
        "products": products,
        "suggestions": similar_products(list(ids), limit=4) if ids else [],
    })


@require_GET
def wishlist_panel(request):
    """Compact wishlist for the slide-out menu (fetched when the sub-panel opens)."""
    ids = Wishlist(request).product_ids
    products = list(Product.objects.for_listing().filter(pk__in=ids)) if ids else []
    return render(request, "wishlist/partials/_menu_panel.html", {"products": products})


@require_POST
def wishlist_toggle(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    wishlist = Wishlist(request)
    saved = wishlist.toggle(product)
    msg = (_("%(name)s saved to your wishlist.") if saved else _("%(name)s removed from your wishlist.")) % {
        "name": product.name
    }
    if is_ajax(request):
        return JsonResponse({"ok": True, "saved": saved, "count": len(wishlist), "message": msg})
    messages.success(request, msg)
    return redirect(safe_next_url(request, "wishlist:detail"))
