from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from catalog.models import Product, ProductVariant
from catalog.related import similar_products
from core.utils import is_ajax, safe_next_url

from .cart import Cart


def _cart_payload(request, cart, message="", ok=True, status=200, **extra):
    """JSON for the AJAX bag. The full-page body is only rendered when the cart page asks for it
    (context=page), so ordinary pages never pay for it."""
    context = {"cart": cart, "request": request}
    payload = {
        "ok": ok,
        "message": message,
        "cart": cart.summary(),
        "drawer_html": render_to_string("cart/partials/_drawer_body.html", context, request=request),
        **extra,
    }
    if (request.POST.get("context") or request.GET.get("context")) == "page":
        payload["page_html"] = render_to_string("cart/partials/_cart_page_body.html", context, request=request)
    return JsonResponse(payload, status=status)


def cart_detail(request):
    cart = Cart(request)
    in_cart = [line.product.pk for line in cart]
    suggestions = similar_products(in_cart, limit=4) if in_cart else \
        Product.objects.for_listing().filter(is_bestseller=True)[:4]
    return render(request, "cart/cart_detail.html", {"suggestions": suggestions})


@require_POST
def cart_add(request):
    cart = Cart(request)
    variant = get_object_or_404(
        ProductVariant.objects.select_related("product"),
        pk=request.POST.get("variant_id") or 0, is_active=True, product__is_active=True,
    )
    try:
        quantity = max(1, int(request.POST.get("quantity", 1)))
    except ValueError:
        quantity = 1

    if not variant.in_stock:
        msg = _("Sorry, %(name)s is currently sold out.") % {"name": variant}
        if is_ajax(request):
            return _cart_payload(request, cart, msg, ok=False, status=400)
        messages.error(request, msg)
        return redirect(safe_next_url(request, variant.product.get_absolute_url()))

    before = cart.quantity_of(variant.pk)
    after = cart.add(variant, quantity)
    if after == before:
        msg = _("You already have the maximum available quantity of %(name)s in your bag.") % {"name": variant}
        ok = False
    else:
        msg = _("%(name)s added to your bag.") % {"name": variant}
        ok = True

    if request.POST.get("buy_now"):
        return redirect("orders:checkout")
    if is_ajax(request):
        return _cart_payload(request, cart, msg, ok=ok, product_name=variant.product.name)
    (messages.success if ok else messages.warning)(request, msg)
    return redirect(safe_next_url(request, "cart:detail"))


@require_POST
def cart_update(request, variant_id):
    cart = Cart(request)
    variant = get_object_or_404(ProductVariant, pk=variant_id)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except ValueError:
        quantity = 1
    if quantity <= 0:
        cart.remove(variant_id)
        msg = _("Item removed from your bag.")
    else:
        final = cart.add(variant, quantity, replace=True)
        msg = _("Bag updated.") if final == quantity else _("Only %(n)s available — quantity adjusted.") % {"n": final}
    if is_ajax(request):
        return _cart_payload(request, cart, msg)
    messages.info(request, msg)
    return redirect("cart:detail")


@require_POST
def cart_swap(request, variant_id):
    """Change the size (variant) of a bag line — only to another size of the same fragrance."""
    cart = Cart(request)
    old = get_object_or_404(ProductVariant, pk=variant_id)
    new = get_object_or_404(ProductVariant, pk=request.POST.get("variant_id") or 0, product_id=old.product_id, is_active=True)
    if new.pk == old.pk:
        msg = _("Bag updated.")
    elif not new.in_stock:
        msg = _("Sorry, %(name)s is sold out.") % {"name": new}
    else:
        final = cart.swap(old.pk, new)
        msg = _("Size changed to %(size)s.") % {"size": new.label}
        if final and final < int(request.POST.get("quantity") or final):
            msg = _("Only %(n)s available — quantity adjusted.") % {"n": final}
    if is_ajax(request):
        return _cart_payload(request, cart, msg)
    messages.info(request, msg)
    return redirect("cart:detail")


@require_POST
def cart_remove(request, variant_id):
    cart = Cart(request)
    cart.remove(variant_id)
    msg = _("Item removed from your bag.")
    if is_ajax(request):
        return _cart_payload(request, cart, msg)
    messages.info(request, msg)
    return redirect(safe_next_url(request, "cart:detail"))


def cart_drawer(request):
    """Drawer contents, fetched (GET) only when the visitor opens the bag."""
    return _cart_payload(request, Cart(request))
