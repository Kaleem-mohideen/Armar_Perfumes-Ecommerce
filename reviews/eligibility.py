"""Who may review what: only customers who actually bought the product."""
from django.conf import settings
from django.utils.translation import gettext as _

from orders.models import Order, OrderItem


def purchased(user, product):
    if not (user and user.is_authenticated):
        return False
    items = OrderItem.objects.filter(order__user=user, product=product)
    if settings.STORE.get("REVIEW_REQUIRES_DELIVERY"):
        items = items.filter(order__status=Order.Status.DELIVERED)
    else:
        items = items.exclude(order__status=Order.Status.CANCELLED)
    return items.exists()


def gate_message(user):
    """Why the review form is hidden (shown in its place)."""
    if not (user and user.is_authenticated):
        return _("Sign in to review — only verified buyers can leave a review.")
    if settings.STORE.get("REVIEW_REQUIRES_DELIVERY"):
        return _("Reviews open once your order of this fragrance has been delivered.")
    if not user.email_verified:
        return _("Only verified buyers can review. Bought it as a guest? Confirm your email to link the order.")
    return _("Only verified buyers can review — reviews open once you've ordered this fragrance.")
