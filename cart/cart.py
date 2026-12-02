"""
Session based shopping bag.

Stored in the session as ``{"<variant_id>": <quantity>}`` so it survives
login (Django keeps session data when cycling the key) and needs no table.
"""
from dataclasses import dataclass
from decimal import Decimal

from django.conf import settings

from django.db.models import Prefetch

from catalog.models import ProductVariant


@dataclass
class CartLine:
    variant: ProductVariant
    quantity: int

    @property
    def product(self):
        return self.variant.product

    @property
    def unit_price(self):
        return self.variant.price

    @property
    def line_total(self):
        return self.variant.price * self.quantity

    @property
    def max_quantity(self):
        return self.variant.max_orderable


class Cart:
    SESSION_KEY = "cart"

    def __init__(self, request):
        self.session = request.session
        data = self.session.get(self.SESSION_KEY)
        self.data = data if isinstance(data, dict) else {}
        self._lines = None
        self._combos = None

    # -- mutation -------------------------------------------------------------
    def add(self, variant, quantity=1, replace=False):
        """Add (or set) a quantity, clamped to stock. Returns the final quantity."""
        key = str(variant.pk)
        current = 0 if replace else self.data.get(key, 0)
        new_quantity = max(0, min(current + int(quantity), variant.max_orderable))
        if new_quantity <= 0:
            self.data.pop(key, None)
        else:
            self.data[key] = new_quantity
        self._save()
        return new_quantity

    def swap(self, old_variant_id, new_variant):
        """Change a line's size, keeping (and merging) the quantity within stock."""
        quantity = int(self.data.pop(str(old_variant_id), 0) or 0)
        if quantity <= 0:
            self._save()
            return 0
        return self.add(new_variant, quantity)

    def remove(self, variant_id):
        self.data.pop(str(variant_id), None)
        self._save()

    def clear(self):
        self.data = {}
        self.session.pop(self.SESSION_KEY, None)
        self.session.modified = True
        self._lines = None
        self._combos = None

    def _save(self):
        self.session[self.SESSION_KEY] = self.data
        self.session.modified = True
        self._lines = None
        self._combos = None

    # -- reading --------------------------------------------------------------
    @property
    def lines(self):
        if self._lines is None:
            ids = [int(k) for k in self.data if str(k).isdigit()]
            variants = (
                ProductVariant.objects.filter(pk__in=ids, is_active=True, product__is_active=True)
                .select_related("product")
                .prefetch_related(
                    "product__media",
                    Prefetch("product__variants", queryset=ProductVariant.objects.filter(is_active=True)),
                )
            )
            by_id = {v.pk: v for v in variants}
            lines, cleaned = [], {}
            for key, qty in self.data.items():
                variant = by_id.get(int(key)) if str(key).isdigit() else None
                if variant and variant.stock_quantity > 0:
                    qty = min(int(qty), variant.max_orderable)
                    lines.append(CartLine(variant, qty))
                    cleaned[key] = qty
            if cleaned != self.data:  # drop removed / sold-out items silently
                self.data = cleaned
                self.session[self.SESSION_KEY] = cleaned
                self.session.modified = True
            self._lines = lines
        return self._lines

    def __iter__(self):
        return iter(self.lines)

    def __len__(self):
        return sum(int(q) for q in self.data.values())

    def __bool__(self):
        return bool(self.data)

    @property
    def count(self):
        return len(self)

    def quantity_of(self, variant_id):
        return self.data.get(str(variant_id), 0)

    @property
    def subtotal(self):
        return sum((line.line_total for line in self.lines), Decimal("0"))

    @property
    def savings(self):
        return sum(
            ((line.variant.compare_at_price - line.variant.price) * line.quantity
             for line in self.lines if line.variant.is_on_sale),
            Decimal("0"),
        )

    @property
    def combos(self):
        """Combo offers completed by this bag (+ 'add one more' suggestions)."""
        if self._combos is None:
            from offers.services import evaluate

            self._combos = evaluate({line.variant.pk: line.quantity for line in self.lines})
        return self._combos

    @property
    def discount(self):
        return Decimal(self.combos.discount or 0)

    @property
    def net_subtotal(self):
        return max(Decimal("0"), self.subtotal - self.discount)

    @property
    def free_shipping_threshold(self):
        return Decimal(settings.STORE["FREE_SHIPPING_THRESHOLD"])

    @property
    def shipping(self):
        if not self.lines or self.net_subtotal >= self.free_shipping_threshold:
            return Decimal("0")
        return Decimal(settings.STORE["SHIPPING_FLAT_RATE"])

    @property
    def total(self):
        return self.net_subtotal + self.shipping

    @property
    def free_shipping_remaining(self):
        return max(Decimal("0"), self.free_shipping_threshold - self.net_subtotal)

    @property
    def free_shipping_progress(self):
        if not self.free_shipping_threshold:
            return 100
        return int(min(100, self.net_subtotal / self.free_shipping_threshold * 100))

    def summary(self):
        from core.templatetags.core_tags import currency

        return {
            "count": self.count,
            "subtotal": currency(self.subtotal),
            "discount": currency(self.discount),
            "shipping": currency(self.shipping),
            "total": currency(self.total),
            "free_shipping_remaining": currency(self.free_shipping_remaining),
            "free_shipping_progress": self.free_shipping_progress,
        }
