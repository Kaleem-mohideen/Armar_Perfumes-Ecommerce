"""
Linking guest orders to customer accounts.

Rules (kept deliberately conservative so nobody can "steal" another
person's order history by signing up with their email):

* Orders placed in *this browser session* (``recent_orders``) are linked on
  sign-in / sign-up when the checkout email matches the account email —
  the person holding the session placed them.
* Every other guest order with the same email is linked **only once the
  email address has been verified** (verification link or password reset,
  both of which prove mailbox ownership).
"""
from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import ngettext

from .models import Order

SESSION_ORDERS_KEY = "recent_orders"


def claim_orders_for(user, numbers=None):
    """
    Attach unowned orders to ``user``. Returns the number of orders linked.

    ``numbers`` — order numbers from the current session. When the email is
    unverified only these (and only if the email matches) are eligible.
    """
    if not user or not user.pk or not user.email:
        return 0
    guest = Order.objects.filter(user__isnull=True, email__iexact=user.email)
    if not user.email_verified:
        if not numbers:
            return 0
        guest = guest.filter(number__in=list(numbers))
    linked = list(guest.values_list("number", flat=True))
    if not linked:
        return 0
    Order.objects.filter(number__in=linked, user__isnull=True).update(user=user)

    from notifications.models import Notification
    from notifications.services import notify

    notify(
        user,
        ngettext("%(n)d past order added to your account", "%(n)d past orders added to your account",
                 len(linked)) % {"n": len(linked)},
        _("Orders you placed as a guest with %(email)s are now in your order history.") % {"email": user.email},
        url=reverse("orders:history"),
        kind=Notification.Kind.ORDER,
    )
    return len(linked)


def claim_session_orders(request, user):
    return claim_orders_for(user, numbers=request.session.get(SESSION_ORDERS_KEY, []))


def remember_order(request, number):
    """Let this browser view the order (success page, detail, tracking)."""
    numbers = [n for n in request.session.get(SESSION_ORDERS_KEY, []) if n != number]
    request.session[SESSION_ORDERS_KEY] = (numbers + [number])[-10:]
