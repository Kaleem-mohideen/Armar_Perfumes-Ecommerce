from django.db import models
from django.utils.translation import gettext_lazy as _


class TimeStampedModel(models.Model):
    """Abstract base model adding created/updated timestamps."""

    created_at = models.DateTimeField(_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(_("updated at"), auto_now=True)

    class Meta:
        abstract = True


class NewsletterSubscriber(TimeStampedModel):
    email = models.EmailField(_("email"), unique=True)
    is_active = models.BooleanField(_("active"), default=True)
    source = models.CharField(_("source"), max_length=60, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("newsletter subscriber")
        verbose_name_plural = _("newsletter subscribers")

    def __str__(self):
        return self.email


class ContactMessage(TimeStampedModel):
    class Topic(models.TextChoices):
        ORDER = "order", _("An existing order")
        PRODUCT = "product", _("Fragrance advice")
        WHOLESALE = "wholesale", _("Wholesale & gifting")
        OTHER = "other", _("Something else")

    name = models.CharField(_("name"), max_length=120)
    email = models.EmailField(_("email"))
    phone = models.CharField(_("phone"), max_length=20, blank=True)
    topic = models.CharField(_("topic"), max_length=20, choices=Topic.choices, default=Topic.PRODUCT)
    message = models.TextField(_("message"))
    is_resolved = models.BooleanField(_("resolved"), default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("contact message")
        verbose_name_plural = _("contact messages")

    def __str__(self):
        return f"{self.name} — {self.get_topic_display()}"


class HeroSlideQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True).select_related("category", "product")


class HeroSlide(TimeStampedModel):
    """Full-width homepage banner slide, fully managed from the admin."""

    class LinkType(models.TextChoices):
        SHOP = "shop", _("Shop — all fragrances")
        NEW = "new", _("Shop — new arrivals")
        BESTSELLERS = "bestsellers", _("Shop — bestsellers")
        OFFERS = "offers", _("Shop — offers")
        CATEGORY = "category", _("A collection (choose below)")
        PRODUCT = "product", _("A product (choose below)")
        SCENT_FINDER = "scent_finder", _("Scent Finder quiz")
        ABOUT = "about", _("Our story")
        CUSTOM = "custom", _("Custom internal path")

    class TextTheme(models.TextChoices):
        LIGHT = "light", _("Light text (for dark images)")
        DARK = "dark", _("Dark text (for light images)")

    class Align(models.TextChoices):
        LEFT = "left", _("Left")
        CENTER = "center", _("Centre")

    eyebrow = models.CharField(_("eyebrow"), max_length=80, blank=True, help_text=_("Small line above the title."))
    title = models.CharField(_("title"), max_length=120)
    highlight = models.CharField(_("highlighted words"), max_length=80, blank=True,
                                 help_text=_("Shown in gold italics after the title."))
    subtitle = models.CharField(_("subtitle"), max_length=240, blank=True)
    image = models.ImageField(_("desktop image"), upload_to="hero/", help_text=_("Landscape, at least 1920×1080."))
    mobile_image = models.ImageField(_("mobile image"), upload_to="hero/", blank=True,
                                     help_text=_("Optional portrait crop (≈1080×1440) for phones."))
    image_alt = models.CharField(_("image description"), max_length=160, blank=True)

    button_label = models.CharField(_("button label"), max_length=40, default=_("Shop now"))
    link_type = models.CharField(_("button links to"), max_length=20, choices=LinkType.choices, default=LinkType.SHOP)
    category = models.ForeignKey("catalog.Category", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    product = models.ForeignKey("catalog.Product", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    custom_path = models.CharField(_("custom path"), max_length=200, blank=True,
                                   help_text=_("Internal path such as /shop/?scent=woody — must exist on this site."))
    secondary_label = models.CharField(_("second button label"), max_length=40, blank=True,
                                       help_text=_("Optional outline button that opens the Scent Finder."))

    text_theme = models.CharField(_("text colour"), max_length=10, choices=TextTheme.choices, default=TextTheme.LIGHT)
    align = models.CharField(_("text alignment"), max_length=10, choices=Align.choices, default=Align.LEFT)
    is_active = models.BooleanField(_("active"), default=True)
    display_order = models.PositiveIntegerField(_("display order"), default=0)

    objects = HeroSlideQuerySet.as_manager()

    class Meta:
        ordering = ["display_order", "id"]
        verbose_name = _("hero slide")
        verbose_name_plural = _("hero slides")

    def __str__(self):
        return self.title

    def clean(self):
        from django.core.exceptions import ValidationError
        from django.urls import Resolver404, resolve

        if self.link_type == self.LinkType.CATEGORY and not self.category:
            raise ValidationError({"category": _("Choose the collection this slide links to.")})
        if self.link_type == self.LinkType.PRODUCT and not self.product:
            raise ValidationError({"product": _("Choose the product this slide links to.")})
        if self.link_type == self.LinkType.CUSTOM:
            path = (self.custom_path or "").split("?")[0].split("#")[0]
            if not path.startswith("/"):
                raise ValidationError({"custom_path": _("Use an internal path starting with “/”.")})
            try:
                resolve(path)
            except Resolver404:
                raise ValidationError({"custom_path": _("This path does not exist on the site.")})

    def get_url(self):
        from django.urls import reverse

        shop = reverse("catalog:product_list")
        links = {
            self.LinkType.SHOP: shop,
            self.LinkType.NEW: f"{shop}?sort=newest",
            self.LinkType.BESTSELLERS: f"{shop}?bestseller=1",
            self.LinkType.OFFERS: f"{shop}?on_sale=1",
            self.LinkType.SCENT_FINDER: reverse("catalog:scent_finder"),
            self.LinkType.ABOUT: reverse("core:about"),
        }
        if self.link_type == self.LinkType.CATEGORY and self.category:
            return self.category.get_absolute_url()
        if self.link_type == self.LinkType.PRODUCT and self.product:
            return self.product.get_absolute_url()
        if self.link_type == self.LinkType.CUSTOM and self.custom_path:
            return self.custom_path
        return links.get(self.link_type, shop)

    @property
    def image_url(self):
        return self.image.url if self.image else ""

    @property
    def mobile_image_url(self):
        return self.mobile_image.url if self.mobile_image else ""
