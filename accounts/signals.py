from django.contrib import messages
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.utils.translation import ngettext


@receiver(user_logged_in, dispatch_uid="accounts.claim_guest_orders")
def claim_guest_orders_on_login(sender, request, user, **kwargs):
    """Bring guest orders into the account as soon as the customer signs in."""
    if request is None:
        return
    from orders.claims import claim_session_orders

    linked = claim_session_orders(request, user)
    if linked and hasattr(request, "_messages"):
        messages.info(request, ngettext(
            "We added %(n)d earlier order to your account.",
            "We added %(n)d earlier orders to your account.", linked) % {"n": linked})
