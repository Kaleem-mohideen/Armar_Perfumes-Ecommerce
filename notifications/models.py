from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Notification(models.Model):
    """An in-account message (order updates, account events, reviews)."""

    class Kind(models.TextChoices):
        ORDER = "order", _("Order")
        ACCOUNT = "account", _("Account")
        REVIEW = "review", _("Review")
        OFFER = "offer", _("Offer")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(_("kind"), max_length=20, choices=Kind.choices, default=Kind.ACCOUNT)
    title = models.CharField(_("title"), max_length=140)
    body = models.CharField(_("message"), max_length=300, blank=True)
    url = models.CharField(_("link"), max_length=300, blank=True)
    is_read = models.BooleanField(_("read"), default=False)
    created_at = models.DateTimeField(_("created"), auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("notification")
        verbose_name_plural = _("notifications")
        indexes = [models.Index(fields=["user", "is_read", "-created_at"], name="notification_inbox_idx")]

    def __str__(self):
        return f"{self.user} · {self.title}"

    @property
    def icon(self):
        return {"order": "package", "account": "user", "review": "star", "offer": "gift"}.get(self.kind, "info")
