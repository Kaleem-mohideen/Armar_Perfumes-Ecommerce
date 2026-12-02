"""
Private, signed links that let a guest reopen their order from any device.

The token carries only the order number; the checkout email is mixed into the
signing salt, so the link can't be forged for another order and never exposes
the customer's email address.
"""
from django.core import signing
from django.urls import reverse

SALT = "orders.access"
MAX_AGE = 60 * 60 * 24 * 180  # 6 months — long enough to cover returns


def _salt(order):
    return f"{SALT}:{order.email.lower()}"


def make_token(order):
    return signing.dumps(order.number, salt=_salt(order))


def token_is_valid(order, token):
    try:
        return signing.loads(token, salt=_salt(order), max_age=MAX_AGE) == order.number
    except signing.BadSignature:
        return False


def access_url(request, order):
    path = reverse("orders:access", args=[order.number, make_token(order)])
    return request.build_absolute_uri(path) if request else path
