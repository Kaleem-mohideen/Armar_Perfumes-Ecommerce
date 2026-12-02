from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from .wishlist import merge_session_wishlist


@receiver(user_logged_in)
def merge_guest_wishlist(sender, request, user, **kwargs):
    if request is not None and hasattr(request, "session"):
        merge_session_wishlist(request, user)
