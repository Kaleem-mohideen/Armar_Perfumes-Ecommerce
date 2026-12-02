from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Avg, Count, Exists, F, Min, OuterRef, Prefetch, Q, Subquery, Sum
from django.db.models.functions import Coalesce
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

from core.models import TimeStampedModel

from .notes_library import NOTE_ICONS, NOTE_PHOTOS, OCCASIONS, SEASONS


def unique_slugify(instance, value, slug_field="slug", max_length=200):
    """Generate a slug that is unique for the model, e.g. royal-oud, royal-oud-2."""
    base = slugify(value)[: max_length - 6] or "item"
    slug, n = base, 2
    model = instance.__class__
    while model.objects.filter(**{slug_field: slug}).exclude(pk=instance.pk).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


# ---------------------------------------------------------------------------
# Category
# ---------------------------------------------------------------------------
class CategoryQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def with_product_count(self):
        return self.annotate(product_count=Count("products", filter=Q(products__is_active=True)))


class Category(models.Model):
    name = models.CharField(_("name"), max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    tagline = models.CharField(_("tagline"), max_length=160, blank=True)
    description = models.TextField(_("description"), blank=True)
    image = models.ImageField(_("image"), upload_to="categories/", blank=True, null=True)
    is_active = models.BooleanField(_("active"), default=True)
    display_order = models.PositiveIntegerField(_("display order"), default=0)

    objects = CategoryQuerySet.as_manager()

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name = _("category")
        verbose_name_plural = _("categories")

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name, max_length=140)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:category", args=[self.slug])



# ---------------------------------------------------------------------------
# Olfactive notes (fully editable in the admin)
# ---------------------------------------------------------------------------
HEX_VALIDATOR_MSG = _("Use a hex colour such as #D8708C.")


def validate_hex(value):
    import re

    if value and not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
        raise ValidationError(HEX_VALIDATOR_MSG)


class NoteFamily(models.Model):
    """An accord family (Citrus, Floral, Woody…) — drives the "main accords" bars."""

    name = models.CharField(_("name"), max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True, blank=True)
    color = models.CharField(_("colour"), max_length=7, default="#CBA769", validators=[validate_hex])
    icon = models.CharField(_("icon"), max_length=30, choices=NOTE_ICONS, default="leaf")
    description = models.CharField(_("what it smells like"), max_length=160, blank=True)
    photo = models.ImageField(_("photo"), upload_to="notes/photos/", blank=True,
                              help_text=_("Optional photo; by default the built-in photo of the chosen icon is used."))
    display_order = models.PositiveIntegerField(_("display order"), default=0)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name = _("note family")
        verbose_name_plural = _("note families")

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name, max_length=70)
        super().save(*args, **kwargs)

    @property
    def icon_url(self):
        return static(f"img/notes/{self.icon}.svg")

    @property
    def photo_url(self):
        if self.photo:
            return self.photo.url
        return static(f"img/notes/photos/{self.icon}.webp") if self.icon in NOTE_PHOTOS else ""

    @property
    def tint(self):
        return self.color


class Note(models.Model):
    """A single ingredient/note, e.g. Bergamot, Taif Rose, Cambodian Oud."""

    name = models.CharField(_("name"), max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    family = models.ForeignKey(NoteFamily, on_delete=models.PROTECT, related_name="notes", verbose_name=_("family"))
    icon = models.CharField(_("icon"), max_length=30, choices=NOTE_ICONS, blank=True,
                            help_text=_("Leave empty to use the family icon."))
    custom_icon = models.FileField(_("custom icon"), upload_to="notes/", blank=True,
                                   help_text=_("Optional SVG/PNG that replaces the built-in illustration."))
    photo = models.ImageField(_("photo"), upload_to="notes/photos/", blank=True,
                              help_text=_("Real photo of the ingredient (square). Empty = the built-in photo for the chosen icon."))
    color = models.CharField(_("colour"), max_length=7, blank=True, validators=[validate_hex],
                             help_text=_("Leave empty to use the family colour."))
    description = models.CharField(_("what it smells like"), max_length=160, blank=True,
                                   help_text=_("One friendly line shown to customers, e.g. “Sharp, juicy and sunny.”"))

    class Meta:
        ordering = ["name"]
        verbose_name = _("note")
        verbose_name_plural = _("notes")

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name, max_length=90)
        super().save(*args, **kwargs)

    @property
    def icon_url(self):
        if self.custom_icon:
            return self.custom_icon.url
        return static(f"img/notes/{self.icon or self.family.icon}.svg")

    @property
    def photo_url(self):
        """Real ingredient photo: uploaded photo → built-in photo for the icon → none."""
        if self.photo:
            return self.photo.url
        key = self.icon or self.family.icon
        return static(f"img/notes/photos/{key}.webp") if key in NOTE_PHOTOS and not self.custom_icon else ""

    @property
    def tint(self):
        return self.color or self.family.color


# ---------------------------------------------------------------------------
# Product
# ---------------------------------------------------------------------------
class ProductQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True, category__is_active=True)

    def with_listing_data(self):
        """
        Annotate price, stock and rating so product cards need no extra queries.
        Correlated subqueries avoid row multiplication from joining two relations.
        """
        from reviews.models import Review

        variants = ProductVariant.objects.filter(product=OuterRef("pk"), is_active=True)
        reviews = Review.objects.filter(product=OuterRef("pk"), is_approved=True)

        def aggregate(qs, expression):
            return Subquery(qs.values("product").annotate(value=expression).values("value")[:1])

        return self.annotate(
            min_price=aggregate(variants, Min("price")),
            total_stock=Coalesce(aggregate(variants, Sum("stock_quantity")), 0),
            avg_rating=aggregate(reviews, Avg("rating")),
            review_count=Coalesce(aggregate(reviews, Count("pk")), 0),
            has_sale=Exists(variants.filter(compare_at_price__gt=F("price"))),
        )

    def with_min_price(self):
        """Only the starting price — for lightweight lists such as search suggestions."""
        variants = ProductVariant.objects.filter(product=OuterRef("pk"), is_active=True)
        return self.annotate(min_price=Subquery(variants.values("product").annotate(v=Min("price")).values("v")[:1]))

    def listing_prefetches(self):
        """Only what a product card needs: images, active variants and notes."""
        return self.prefetch_related(
            Prefetch("media", queryset=ProductMedia.objects.filter(media_type=ProductMedia.MediaType.IMAGE)
                     .only("id", "product_id", "media_type", "image", "alt_text", "is_primary", "display_order")),
            Prefetch("variants", queryset=ProductVariant.objects.filter(is_active=True)),
            Prefetch("product_notes", queryset=ProductNote.objects.select_related("note__family")),
        )

    def for_listing(self):
        return (
            self.active()
            .with_listing_data()
            .select_related("category")
            .defer("description", "category__description")
            .listing_prefetches()
        )


class Product(TimeStampedModel):
    class Concentration(models.TextChoices):
        ATTAR = "attar", _("Attar")
        CONCENTRATED_OIL = "concentrated_oil", _("Concentrated Oil")

    class Gender(models.TextChoices):
        MEN = "men", _("Men")
        WOMEN = "women", _("Women")
        UNISEX = "unisex", _("Unisex")

    class ScentProfile(models.TextChoices):
        WOODY = "woody", _("Woody")
        FLORAL = "floral", _("Floral")
        ORIENTAL = "oriental", _("Oriental")
        FRESH = "fresh", _("Fresh")
        SPICY = "spicy", _("Spicy")

    class Longevity(models.TextChoices):
        SHORT = "short", _("Short · 2–4 hours")
        MODERATE = "moderate", _("Moderate · 4–6 hours")
        LONG = "long", _("Long · 6–10 hours")
        VERY_LONG = "very_long", _("Very long · 10+ hours")

    class Projection(models.TextChoices):
        INTIMATE = "intimate", _("Intimate · close to skin")
        MODERATE = "moderate", _("Moderate · arm's length")
        STRONG = "strong", _("Strong · fills a room")
        ENORMOUS = "enormous", _("Enormous · leaves a trail")

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products", verbose_name=_("category"))
    name = models.CharField(_("name"), max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    sku = models.CharField(_("SKU"), max_length=60, unique=True)
    short_description = models.CharField(_("short description"), max_length=300, blank=True)
    description = models.TextField(_("description"), blank=True)

    concentration = models.CharField(_("concentration"), max_length=30, choices=Concentration.choices, default=Concentration.ATTAR)
    scent_profile = models.CharField(_("scent profile"), max_length=30, choices=ScentProfile.choices, blank=True)
    gender = models.CharField(_("gender"), max_length=20, choices=Gender.choices, default=Gender.UNISEX)
    seasons = models.JSONField(_("best seasons"), default=list, blank=True)
    occasions = models.JSONField(_("occasions"), default=list, blank=True)
    notes = models.ManyToManyField("Note", through="ProductNote", related_name="products", blank=True)
    longevity = models.CharField(_("longevity"), max_length=20, choices=Longevity.choices, blank=True)
    projection = models.CharField(_("projection"), max_length=20, choices=Projection.choices, blank=True)

    is_active = models.BooleanField(_("active"), default=True)
    is_featured = models.BooleanField(_("featured"), default=False)
    is_bestseller = models.BooleanField(_("bestseller"), default=False)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("product")
        verbose_name_plural = _("products")
        indexes = [
            models.Index(fields=["is_active", "is_featured"]),
            models.Index(fields=["is_active", "is_bestseller"]),
            models.Index(fields=["concentration", "gender"]),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("catalog:product_detail", args=[self.slug])

    # -- media -------------------------------------------------------------
    @property
    def images(self):
        return [m for m in self.media.all() if m.media_type == ProductMedia.MediaType.IMAGE and m.image]

    @property
    def videos(self):
        return [m for m in self.media.all() if m.media_type == ProductMedia.MediaType.VIDEO and m.video]

    @property
    def primary_image(self):
        images = self.images
        for media in images:
            if media.is_primary:
                return media
        return images[0] if images else None

    @property
    def secondary_image(self):
        primary = self.primary_image
        for media in self.images:
            if media != primary:
                return media
        return None

    # -- variants & pricing -------------------------------------------------
    @property
    def active_variants(self):
        return [v for v in self.variants.all() if v.is_active]

    @property
    def default_variant(self):
        """Cheapest variant in stock, otherwise the cheapest one."""
        variants = sorted(self.active_variants, key=lambda v: v.price)
        in_stock = [v for v in variants if v.in_stock]
        return (in_stock or variants or [None])[0]

    @property
    def price_from(self):
        if getattr(self, "min_price", None) is not None:
            return self.min_price
        variant = self.default_variant
        return variant.price if variant else None

    @property
    def has_multiple_prices(self):
        return len({v.price for v in self.active_variants}) > 1

    @property
    def best_discount_percent(self):
        return max((v.discount_percent for v in self.active_variants), default=0)

    @property
    def in_stock(self):
        return any(v.in_stock for v in self.active_variants)

    # -- presentation -------------------------------------------------------
    @property
    def is_new(self):
        days = settings.STORE.get("NEW_PRODUCT_DAYS", 45)
        return bool(self.created_at and self.created_at >= timezone.now() - timedelta(days=days))

    # -- notes, accords & character (computed from prefetched rows, no extra queries)
    @property
    def layered_notes(self):
        return list(self.product_notes.all())

    def notes_for(self, layer):
        return [pn for pn in self.layered_notes if pn.layer == layer]

    @property
    def top_notes(self):
        return self.notes_for(ProductNote.Layer.TOP)

    @property
    def heart_notes(self):
        return self.notes_for(ProductNote.Layer.HEART)

    @property
    def base_notes(self):
        return self.notes_for(ProductNote.Layer.BASE)

    @property
    def pyramid(self):
        tiers = []
        for layer, timing, text in (
            (ProductNote.Layer.TOP, _("First 15 minutes"), _("The bright first impression.")),
            (ProductNote.Layer.HEART, _("15 min – 4 hours"), _("The character that blooms on your skin.")),
            (ProductNote.Layer.BASE, _("4 hours & beyond"), _("The warm trail that lingers.")),
        ):
            notes = self.notes_for(layer)
            if notes:
                tiers.append({"layer": layer, "key": layer.name.lower(), "label": layer.label, "timing": timing, "text": text, "notes": notes})
        return tiers

    @property
    def key_notes(self):
        """Up to three signature notes (Note objects) for cards."""
        ranked = sorted(self.layered_notes, key=lambda pn: (-pn.intensity, -pn.layer, pn.display_order))
        seen, result = set(), []
        for pn in ranked:
            if pn.note_id not in seen:
                seen.add(pn.note_id)
                result.append(pn.note)
        return result[:3]

    @property
    def key_note_names(self):
        return [note.name for note in self.key_notes]

    @property
    def accords(self):
        """Main accords as percentages — weighted by note intensity and layer (base notes last longest)."""
        weights = {ProductNote.Layer.TOP: 0.8, ProductNote.Layer.HEART: 1.0, ProductNote.Layer.BASE: 1.2}
        totals, families = {}, {}
        for pn in self.layered_notes:
            family = pn.note.family
            families[family.pk] = family
            totals[family.pk] = totals.get(family.pk, 0) + pn.intensity * weights.get(pn.layer, 1)
        if not totals:
            return []
        strongest = max(totals.values())
        ranked = sorted(totals.items(), key=lambda item: -item[1])[:5]
        return [{"family": families[pk], "percent": round(value / strongest * 100)} for pk, value in ranked]

    @property
    def season_items(self):
        labels = dict(SEASONS)
        return [{"key": key, "label": labels[key], "icon": static(f"img/notes/season-{key}.svg")} for key in self.seasons if key in labels]

    @property
    def occasion_items(self):
        labels = dict(OCCASIONS)
        return [{"key": key, "label": labels[key], "icon": static(f"img/notes/occ-{key}.svg")} for key in self.occasions if key in labels]

    @property
    def scent_timeline(self):
        """Bell curves (SVG paths, 0–300 × 0–100) showing when each layer is most noticeable."""
        hours = {1: 4, 2: 6, 3: 9, 4: 12}.get(self.longevity_level, 8)
        curves = []
        specs = ((ProductNote.Layer.TOP, 0.02, 0.1, 0.10), (ProductNote.Layer.HEART, 0.12, 0.35, 0.45), (ProductNote.Layer.BASE, 0.3, 0.75, 1.0))
        for layer, start, peak, end in specs:
            if not self.notes_for(layer):
                continue
            x0, xp, x1 = 300 * start, 300 * peak, 300 * min(end, 1.0)
            x1 = max(x1, xp + 40)
            height = {ProductNote.Layer.TOP: 62, ProductNote.Layer.HEART: 82, ProductNote.Layer.BASE: 70}[layer]
            top = 100 - height
            path = f"M{x0:.0f} 100 C{x0 + (xp - x0) * .6:.0f} 100 {xp - (xp - x0) * .5:.0f} {top} {xp:.0f} {top} C{xp + (x1 - xp) * .5:.0f} {top} {x1 - (x1 - xp) * .4:.0f} 100 {min(x1, 300):.0f} 100Z"
            curves.append({"key": layer.name.lower(), "label": layer.label, "path": path, "peak_x": round(xp), "peak_y": top})
        marks = [{"x": round(300 * i / 4), "label": f"{round(hours * i / 4)}h"} for i in range(5)]
        return {"curves": curves, "marks": marks, "hours": hours}

    @property
    def rating(self):
        value = getattr(self, "avg_rating", None)
        if value is None:
            value = self.reviews.filter(is_approved=True).aggregate(v=Avg("rating"))["v"]
        return round(float(value or 0), 1)

    @property
    def longevity_level(self):
        return _level(self.longevity, self.Longevity.values)

    @property
    def projection_level(self):
        return _level(self.projection, self.Projection.values)

    @property
    def palette(self):
        """Colour palette used by the illustrated bottle when no photo exists."""
        return SCENT_PALETTES.get(self.scent_profile or "", DEFAULT_PALETTE)

    @property
    def bottle_shape(self):
        return (self.pk or 0) % 3

    @classmethod
    def scent_family_guide(cls):
        return [
            {"value": value, "label": label, **SCENT_FAMILY_INFO[value], "palette": SCENT_PALETTES[value],
             "image": f"img/families/{value}.jpg"}
            for value, label in cls.ScentProfile.choices
        ]


def _level(value, values):
    """Convert a choice into a 1–4 meter level."""
    try:
        return values.index(value) + 1
    except ValueError:
        return 0


DEFAULT_PALETTE = {"liquid": "#B8893E", "liquid_dark": "#6B4A1C", "glow": "#E3C88C"}
SCENT_PALETTES = {
    "woody": {"liquid": "#9A6232", "liquid_dark": "#4A2A12", "glow": "#D9A066"},
    "floral": {"liquid": "#C9828D", "liquid_dark": "#7A3344", "glow": "#F0B8C0"},
    "oriental": {"liquid": "#A8482F", "liquid_dark": "#5A1A10", "glow": "#E89A6A"},
    "fresh": {"liquid": "#B9C79A", "liquid_dark": "#5E7048", "glow": "#E2EDC4"},
    "spicy": {"liquid": "#C06A2A", "liquid_dark": "#6A300C", "glow": "#F0A55A"},
}
SCENT_FAMILY_INFO = {
    "woody": {
        "description": _("Oud, sandalwood and vetiver — warm, grounding and timeless."),
        "notes": [_("Oud"), _("Sandalwood"), _("Cedar")],
        "mood": _("Grounded · Confident"),
    },
    "floral": {
        "description": _("Taif rose, jasmine and mogra — romantic, luminous petals."),
        "notes": [_("Rose"), _("Jasmine"), _("Mogra")],
        "mood": _("Romantic · Radiant"),
    },
    "oriental": {
        "description": _("Amber, musk and resins — opulent, sensual and deep."),
        "notes": [_("Amber"), _("Musk"), _("Resins")],
        "mood": _("Opulent · Sensual"),
    },
    "fresh": {
        "description": _("Citrus, green leaves and petrichor — clean and uplifting."),
        "notes": [_("Bergamot"), _("Vetiver"), _("Rain")],
        "mood": _("Clean · Uplifting"),
    },
    "spicy": {
        "description": _("Saffron, cardamom and clove — bold, vibrant warmth."),
        "notes": [_("Saffron"), _("Cardamom"), _("Clove")],
        "mood": _("Bold · Magnetic"),
    },
}


# ---------------------------------------------------------------------------
# Variant
# ---------------------------------------------------------------------------
class ProductVariant(models.Model):
    """A sellable size/price option, e.g. 3ml tester or 12ml bottle."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants", verbose_name=_("product"))
    label = models.CharField(_("label"), max_length=80, help_text=_("e.g. 6 ml"))
    volume_ml = models.DecimalField(_("volume (ml)"), max_digits=7, decimal_places=2)
    price = models.DecimalField(_("price"), max_digits=10, decimal_places=2)
    compare_at_price = models.DecimalField(
        _("compare-at price"), max_digits=10, decimal_places=2, blank=True, null=True,
        help_text=_("Original price — shown struck through when higher than the price."),
    )
    stock_quantity = models.PositiveIntegerField(_("stock quantity"), default=0)
    is_active = models.BooleanField(_("active"), default=True)

    class Meta:
        ordering = ["volume_ml"]
        verbose_name = _("variant")
        verbose_name_plural = _("variants")
        constraints = [
            models.UniqueConstraint(fields=["product", "label"], name="unique_product_variant_label"),
        ]
        indexes = [models.Index(fields=["product", "is_active", "price"], name="variant_listing_idx")]

    def __str__(self):
        return f"{self.product.name} - {self.label}"

    def clean(self):
        if self.compare_at_price is not None and self.compare_at_price <= self.price:
            raise ValidationError({"compare_at_price": _("Compare-at price must be higher than the price.")})

    @property
    def in_stock(self):
        return self.is_active and self.stock_quantity > 0

    @property
    def is_low_stock(self):
        return 0 < self.stock_quantity <= settings.STORE.get("LOW_STOCK_THRESHOLD", 5)

    @property
    def is_on_sale(self):
        return bool(self.compare_at_price and self.compare_at_price > self.price)

    @property
    def discount_percent(self):
        if not self.is_on_sale:
            return 0
        return int(((self.compare_at_price - self.price) / self.compare_at_price * 100).quantize(Decimal("1")))

    @property
    def max_orderable(self):
        return min(self.stock_quantity, settings.STORE.get("MAX_QUANTITY_PER_ITEM", 10))


# ---------------------------------------------------------------------------
# Media
# ---------------------------------------------------------------------------
class ProductMedia(models.Model):
    class MediaType(models.TextChoices):
        IMAGE = "image", _("Image")
        VIDEO = "video", _("Video")

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="media", verbose_name=_("product"))
    media_type = models.CharField(_("media type"), max_length=10, choices=MediaType.choices, default=MediaType.IMAGE)
    image = models.ImageField(_("image"), upload_to="products/images/", blank=True, null=True)
    video = models.FileField(_("video"), upload_to="products/videos/", blank=True, null=True)
    alt_text = models.CharField(_("alt text"), max_length=180, blank=True)
    is_primary = models.BooleanField(_("primary"), default=False)
    display_order = models.PositiveIntegerField(_("display order"), default=0)

    class Meta:
        ordering = ["-is_primary", "display_order", "id"]
        verbose_name = _("product media")
        verbose_name_plural = _("product media")

    def __str__(self):
        return f"{self.product.name} - {self.get_media_type_display()}"

    def clean(self):
        if self.media_type == self.MediaType.IMAGE and not self.image:
            raise ValidationError({"image": _("Upload an image for image media.")})
        if self.media_type == self.MediaType.VIDEO and not self.video:
            raise ValidationError({"video": _("Upload a video file for video media.")})

    def save(self, *args, **kwargs):
        if self.is_primary:
            ProductMedia.objects.filter(product=self.product, is_primary=True).exclude(pk=self.pk).update(is_primary=False)
        super().save(*args, **kwargs)

    @property
    def alt(self):
        return self.alt_text or self.product.name


class ProductNote(models.Model):
    """A note placed in a product's pyramid (top / heart / base) with its intensity."""

    class Layer(models.IntegerChoices):
        TOP = 1, _("Top notes")
        HEART = 2, _("Heart notes")
        BASE = 3, _("Base notes")

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="product_notes", verbose_name=_("product"))
    note = models.ForeignKey(Note, on_delete=models.PROTECT, related_name="product_notes", verbose_name=_("note"))
    layer = models.PositiveSmallIntegerField(_("layer"), choices=Layer.choices, default=Layer.HEART)
    intensity = models.PositiveSmallIntegerField(
        _("intensity"), default=3, choices=[(i, str(i)) for i in range(1, 6)],
        help_text=_("1 = a whisper, 5 = the star of the show. Drives the accord bars."),
    )
    display_order = models.PositiveIntegerField(_("order"), default=0)

    class Meta:
        ordering = ["layer", "display_order", "-intensity", "id"]
        verbose_name = _("fragrance note")
        verbose_name_plural = _("fragrance notes (pyramid)")
        constraints = [models.UniqueConstraint(fields=["product", "note", "layer"], name="unique_note_per_layer")]
        indexes = [models.Index(fields=["note", "product"])]

    def __str__(self):
        return f"{self.get_layer_display()}: {self.note}"

    @property
    def intensity_range(self):
        return range(1, 6)
