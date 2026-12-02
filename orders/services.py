from django.db import transaction
from django.db.models import F
from django.utils.translation import gettext as _

from accounts.models import Address
from catalog.models import ProductVariant

from .models import OrderItem


class OutOfStockError(Exception):
    pass


@transaction.atomic
def create_order_from_cart(cart, form, user=None):
    """
    Turn the bag into an order.

    Variants are locked (SELECT … FOR UPDATE on databases that support it)
    so two customers can never buy the last bottle twice.
    """
    lines = list(cart)
    if not lines:
        raise OutOfStockError(_("Your bag is empty."))

    variants = {
        v.pk: v
        for v in ProductVariant.objects.select_for_update().select_related("product")
        .filter(pk__in=[line.variant.pk for line in lines])
    }
    for line in lines:
        variant = variants.get(line.variant.pk)
        if not variant or not variant.is_active or variant.stock_quantity < line.quantity:
            raise OutOfStockError(
                _("Sorry — only %(n)s of %(name)s left. Please update your bag.")
                % {"n": variant.stock_quantity if variant else 0, "name": line.variant}
            )

    order = form.save(commit=False)
    order.user = user if user and user.is_authenticated else None
    order.subtotal = cart.subtotal
    order.discount = cart.discount
    order.discount_note = cart.combos.label
    order.shipping_cost = cart.shipping
    order.total = cart.total
    order.save()

    OrderItem.objects.bulk_create([
        OrderItem(
            order=order,
            product=line.variant.product,
            variant=line.variant,
            product_name=line.variant.product.name,
            variant_label=line.variant.label,
            sku=line.variant.product.sku,
            unit_price=line.variant.price,
            quantity=line.quantity,
        )
        for line in lines
    ])
    for line in lines:
        ProductVariant.objects.filter(pk=line.variant.pk).update(stock_quantity=F("stock_quantity") - line.quantity)

    if order.user and form.cleaned_data.get("save_address"):
        address_fields = ["full_name", "line1", "line2", "city", "state", "postal_code"]
        exists = Address.objects.filter(user=order.user, **{f: getattr(order, f) for f in address_fields}).exists()
        if not exists:
            Address.objects.create(
                user=order.user, phone_number=order.phone_number,
                **{f: getattr(order, f) for f in address_fields},
            )
    cart.clear()
    return order
