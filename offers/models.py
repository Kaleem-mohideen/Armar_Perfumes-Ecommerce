from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Prefetch, Q
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from catalog.models import ProductMedia, ProductNote, ProductVariant, unique_slugify
from core.models import TimeStampedModel


class ComboQuerySet(models.QuerySet):
    def live(self):
        now = timezone.now()
        return self.filter(is_active=True).filter(Q(starts_at__isnull=True) | Q(starts_at__lte=now)).filter(
            Q(ends_at__isnull=True) | Q(ends_at__gte=now))

    def with_items_light(self):
        """Items with variant & product only — enough for bag pricing (2 queries)."""
        return self.prefetch_related(
            Prefetch("items", queryset=ComboItem.objects.select_related("variant__product").order_by("display_order", "id")))

    def with_items(self):
        """Items, their variant & product, product images and notes — 4 queries for any number of combos."""
        return self.prefetch_related(
            Prefetch("items", queryset=ComboItem.objects.select_related("variant__product__category").order_by("display_order", "id")),
            Prefetch("items__variant__product__media", queryset=ProductMedia.objects.filter(media_type=ProductMedia.MediaType.IMAGE)),
            Prefetch("items__variant__product__product_notes", queryset=ProductNote.objects.select_related("note__family")),
        )


class Combo(TimeStampedModel):
    """A bundle of fragrances sold together at a special price."""

    class DiscountType(models.TextChoices):
        PERCENT = "percent", _("Percentage off the bundle")
        FIXED_PRICE = "fixed_price", _("Fixed bundle price")
        AMOUNT_OFF = "amount_off", _("Amount off the bundle")

    name = models.CharField(_("name"), max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    tagline = models.CharField(_("tagline"), max_length=160, blank=True, help_text=_("e.g. Two ouds for day and night"))
    description = models.TextField(_("description"), blank=True)
    discount_type = models.CharField(_("discount type"), max_length=20, choices=DiscountType.choices, default=DiscountType.PERCENT)
    discount_value = models.DecimalField(_("discount value"), max_digits=10, decimal_places=2,
                                         help_text=_("Percent (e.g. 15), bundle price (e.g. 2499) or amount off (e.g. 300)."))
    is_active = models.BooleanField(_("active"), default=True)
    is_featured = models.BooleanField(_("show on homepage"), default=True)
    starts_at = models.DateTimeField(_("starts"), null=True, blank=True)
    ends_at = models.DateTimeField(_("ends"), null=True, blank=True)
    display_order = models.PositiveIntegerField(_("display order"), default=0)

    objects = ComboQuerySet.as_manager()

    class Meta:
        ordering = ["display_order", "-created_at"]
        verbose_name = _("combo offer")
        verbose_name_plural = _("combo offers")

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name, max_length=140)
        super().save(*args, **kwargs)

    def clean(self):
        if self.discount_type == self.DiscountType.PERCENT and not (0 < self.discount_value < 100):
            raise ValidationError({"discount_value": _("A percentage must be between 0 and 100.")})
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({"ends_at": _("The end must be after the start.")})

    def get_absolute_url(self):
        return f"{reverse('offers:list')}#combo-{self.slug}"

    # -- pricing (uses the prefetched items) ------------------------------------
    @property
    def item_list(self):
        return list(self.items.all())

    @property
    def regular_price(self):
        return sum((i.variant.price * i.quantity for i in self.item_list), Decimal("0"))

    @property
    def price(self):
        regular = self.regular_price
        value = Decimal(self.discount_value or 0)
        if self.discount_type == self.DiscountType.PERCENT:
            price = regular * (Decimal("100") - value) / Decimal("100")
        elif self.discount_type == self.DiscountType.FIXED_PRICE:
            price = min(value, regular)
        else:
            price = regular - value
        return max(Decimal("0"), price.quantize(Decimal("1"), rounding=ROUND_HALF_UP))

    @property
    def savings(self):
        return self.regular_price - self.price

    @property
    def savings_percent(self):
        regular = self.regular_price
        return int((self.savings / regular * 100).quantize(Decimal("1"))) if regular else 0

    @property
    def is_available(self):
        items = self.item_list
        return bool(items) and all(i.variant.is_active and i.variant.product.is_active and i.variant.stock_quantity >= i.quantity for i in items)


class ComboItem(models.Model):
    combo = models.ForeignKey(Combo, on_delete=models.CASCADE, related_name="items", verbose_name=_("combo"))
    variant = models.ForeignKey(ProductVariant, on_delete=models.CASCADE, related_name="combo_items", verbose_name=_("product & size"))
    quantity = models.PositiveSmallIntegerField(_("quantity"), default=1)
    display_order = models.PositiveIntegerField(_("order"), default=0)

    class Meta:
        ordering = ["display_order", "id"]
        verbose_name = _("item")
        verbose_name_plural = _("items in this combo")
        constraints = [models.UniqueConstraint(fields=["combo", "variant"], name="unique_combo_variant")]
        indexes = [models.Index(fields=["variant", "combo"])]

    def __str__(self):
        return f"{self.quantity} × {self.variant}"
