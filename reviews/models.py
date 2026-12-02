from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import TimeStampedModel


class Review(TimeStampedModel):
    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(
        _("rating"), validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(_("title"), max_length=120, blank=True)
    body = models.TextField(_("review"), max_length=2000)
    is_verified_purchase = models.BooleanField(_("verified purchase"), default=False)
    is_approved = models.BooleanField(
        _("approved"), default=True, help_text=_("Untick to hide this review from the storefront."),
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("review")
        verbose_name_plural = _("reviews")
        constraints = [
            models.UniqueConstraint(fields=["product", "user"], name="one_review_per_customer"),
        ]
        indexes = [models.Index(fields=["product", "is_approved", "-created_at"], name="review_listing_idx")]

    def __str__(self):
        return f"{self.product} · {self.rating}★ by {self.user}"

    @property
    def has_media(self):
        return bool(self.media.all())

    @property
    def author_name(self):
        first = self.user.first_name or self.user.email.split("@")[0]
        last = (self.user.last_name[:1] + ".") if self.user.last_name else ""
        return f"{first} {last}".strip()


def review_media_path(instance, filename):
    return f"reviews/{instance.kind}s/{filename}"


class ReviewMedia(models.Model):
    """A customer photo or short video attached to a review (validated & re-encoded on upload)."""

    class Kind(models.TextChoices):
        IMAGE = "image", _("Photo")
        VIDEO = "video", _("Video")

    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name="media", verbose_name=_("review"))
    kind = models.CharField(_("kind"), max_length=10, choices=Kind.choices, default=Kind.IMAGE)
    file = models.FileField(_("file"), upload_to=review_media_path)
    thumbnail = models.FileField(_("thumbnail"), upload_to="reviews/thumbs/", blank=True)
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    display_order = models.PositiveSmallIntegerField(_("display order"), default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_order", "id"]
        verbose_name = _("review photo / video")
        verbose_name_plural = _("review photos & videos")

    def __str__(self):
        return f"{self.get_kind_display()} for {self.review_id}"

    @property
    def is_video(self):
        return self.kind == self.Kind.VIDEO

    @property
    def thumb_url(self):
        return self.thumbnail.url if self.thumbnail else self.file.url
