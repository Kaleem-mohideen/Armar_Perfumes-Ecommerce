import secrets

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from core.models import TimeStampedModel


def generate_order_number():
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no ambiguous 0/O/1/I
    return "AF-" + "".join(secrets.choice(alphabet) for _ in range(8))


class Order(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", _("Order placed")
        CONFIRMED = "confirmed", _("Confirmed")
        PROCESSING = "processing", _("Being prepared")
        SHIPPED = "shipped", _("Shipped")
        DELIVERED = "delivered", _("Delivered")
        CANCELLED = "cancelled", _("Cancelled")

    class PaymentMethod(models.TextChoices):
        COD = "cod", _("Cash on delivery")
        ONLINE = "online", _("Online payment")

    class PaymentStatus(models.TextChoices):
        UNPAID = "unpaid", _("Unpaid")
        PAID = "paid", _("Paid")
        REFUNDED = "refunded", _("Refunded")

    TRACKING_STEPS = [Status.PENDING, Status.CONFIRMED, Status.PROCESSING, Status.SHIPPED, Status.DELIVERED]

    number = models.CharField(_("order number"), max_length=20, unique=True, default=generate_order_number, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders")

    # Contact
    email = models.EmailField(_("email"))
    phone_number = models.CharField(_("phone number"), max_length=20)

    # Shipping address snapshot (kept even if the customer edits their address book)
    full_name = models.CharField(_("full name"), max_length=150)
    line1 = models.CharField(_("address line 1"), max_length=255)
    line2 = models.CharField(_("address line 2"), max_length=255, blank=True)
    city = models.CharField(_("city"), max_length=100)
    state = models.CharField(_("state"), max_length=100)
    postal_code = models.CharField(_("PIN / postal code"), max_length=12)
    country = models.CharField(_("country"), max_length=80, default="India")
    notes = models.TextField(_("order notes"), blank=True)
    is_gift = models.BooleanField(_("gift wrap"), default=False)
    gift_message = models.CharField(_("gift message"), max_length=250, blank=True)

    status = models.CharField(_("status"), max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    payment_method = models.CharField(_("payment method"), max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.COD)
    payment_status = models.CharField(_("payment status"), max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.UNPAID)
    tracking_number = models.CharField(_("courier tracking number"), max_length=80, blank=True)

    subtotal = models.DecimalField(_("subtotal"), max_digits=10, decimal_places=2, default=0)
    shipping_cost = models.DecimalField(_("shipping"), max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(_("discount"), max_digits=10, decimal_places=2, default=0)
    discount_note = models.CharField(_("discount applied"), max_length=255, blank=True)
    total = models.DecimalField(_("total"), max_digits=10, decimal_places=2, default=0)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("order")
        verbose_name_plural = _("orders")

    def __str__(self):
        return self.number

    def get_absolute_url(self):
        return reverse("orders:detail", args=[self.number])

    @property
    def first_name(self):
        return (self.full_name or "").split(" ")[0]

    @property
    def item_count(self):
        return sum(item.quantity for item in self.items.all())

    @property
    def address_lines(self):
        parts = [self.line1, self.line2, f"{self.city}, {self.state} {self.postal_code}", self.country]
        return [p for p in parts if p]

    @property
    def tracking_timeline(self):
        """Steps for the visual tracker: [{label, state: done|current|upcoming}]"""
        if self.status == self.Status.CANCELLED:
            return [
                {"label": self.Status.PENDING.label, "state": "done"},
                {"label": self.Status.CANCELLED.label, "state": "cancelled"},
            ]
        current = self.TRACKING_STEPS.index(self.status)
        return [
            {"label": step.label, "state": "done" if i < current else "current" if i == current else "upcoming"}
            for i, step in enumerate(self.TRACKING_STEPS)
        ]


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("catalog.Product", on_delete=models.SET_NULL, null=True, related_name="order_items")
    variant = models.ForeignKey("catalog.ProductVariant", on_delete=models.SET_NULL, null=True, related_name="order_items")
    # Snapshots so history stays accurate after catalogue edits
    product_name = models.CharField(_("product"), max_length=180)
    variant_label = models.CharField(_("size"), max_length=80)
    sku = models.CharField(_("SKU"), max_length=60, blank=True)
    unit_price = models.DecimalField(_("unit price"), max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(_("quantity"))

    class Meta:
        verbose_name = _("order item")
        verbose_name_plural = _("order items")

    def __str__(self):
        return f"{self.quantity} × {self.product_name} ({self.variant_label})"

    @property
    def line_total(self):
        return self.unit_price * self.quantity
