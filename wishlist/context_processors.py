from django.utils.functional import SimpleLazyObject

from .wishlist import Wishlist


def wishlist(request):
    lazy = SimpleLazyObject(lambda: Wishlist(request))
    return {
        "wishlist": lazy,
        "wishlist_ids": SimpleLazyObject(lambda: lazy.product_ids),
    }
