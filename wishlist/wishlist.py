"""
Wishlist service — guests keep favourites in the session, members in the
database. On sign-in the guest list is merged into the account (signals.py).
"""
from .models import WishlistItem

SESSION_KEY = "wishlist"


class Wishlist:
    def __init__(self, request):
        self.request = request
        self.user = request.user if request.user.is_authenticated else None
        self._ids = None

    @property
    def product_ids(self):
        if self._ids is None:
            if self.user:
                self._ids = set(WishlistItem.objects.filter(user=self.user).values_list("product_id", flat=True))
            else:
                self._ids = {int(i) for i in self.request.session.get(SESSION_KEY, [])}
        return self._ids

    def __contains__(self, product_id):
        return product_id in self.product_ids

    def __len__(self):
        return len(self.product_ids)

    def toggle(self, product):
        """Add or remove ``product``. Returns True if it is now saved."""
        if product.pk in self.product_ids:
            self.remove(product)
            return False
        self.add(product)
        return True

    def add(self, product):
        if self.user:
            WishlistItem.objects.get_or_create(user=self.user, product=product)
        else:
            ids = set(self.request.session.get(SESSION_KEY, []))
            ids.add(product.pk)
            self.request.session[SESSION_KEY] = sorted(ids)
        self.product_ids.add(product.pk)

    def remove(self, product):
        if self.user:
            WishlistItem.objects.filter(user=self.user, product=product).delete()
        else:
            ids = set(self.request.session.get(SESSION_KEY, []))
            ids.discard(product.pk)
            self.request.session[SESSION_KEY] = sorted(ids)
        self.product_ids.discard(product.pk)


def merge_session_wishlist(request, user):
    ids = request.session.pop(SESSION_KEY, [])
    if not ids:
        return
    from catalog.models import Product

    existing = set(WishlistItem.objects.filter(user=user).values_list("product_id", flat=True))
    WishlistItem.objects.bulk_create(
        [WishlistItem(user=user, product=p) for p in Product.objects.filter(pk__in=ids).exclude(pk__in=existing)],
        ignore_conflicts=True,
    )
