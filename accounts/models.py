from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models, transaction
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from core.models import TimeStampedModel

from .managers import UserManager

phone_validator = RegexValidator(
    regex=r"^\+?[0-9\s\-]{7,20}$",
    message=_("Enter a valid phone number, e.g. +91 98765 43210."),
)


class User(AbstractUser):
    """
    Custom user model — customers sign in with their email address.

    Defined before the first migration so the project never depends on
    ``auth.User``. Always reference it through ``settings.AUTH_USER_MODEL``
    or ``get_user_model()``.
    """

    username = None
    email = models.EmailField(_("email address"), unique=True)
    phone_number = models.CharField(_("phone number"), max_length=20, blank=True, validators=[phone_validator])
    date_of_birth = models.DateField(_("date of birth"), blank=True, null=True)
    accepts_marketing = models.BooleanField(
        _("accepts marketing"), default=False,
        help_text=_("Customer agreed to receive offers and new launch emails."),
    )
    email_verified = models.BooleanField(
        _("email verified"), default=False,
        help_text=_("Proven ownership of the email address — earlier guest orders are linked only after this."),
    )
    email_verified_at = models.DateTimeField(_("email verified at"), null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []  # email & password are prompted automatically

    objects = UserManager()

    class Meta:
        ordering = ["-date_joined"]
        verbose_name = _("customer")
        verbose_name_plural = _("customers")

    def __str__(self):
        return self.get_full_name() or self.email

    def save(self, *args, **kwargs):
        self.email = UserManager.normalize_email_address(self.email)
        super().save(*args, **kwargs)

    @property
    def display_name(self):
        return self.first_name or self.email.split("@")[0]

    @property
    def initials(self):
        letters = (self.first_name[:1] + self.last_name[:1]) or self.email[:1]
        return letters.upper()

    @property
    def default_address(self):
        return self.addresses.filter(is_default=True).first() or self.addresses.first()


class Address(TimeStampedModel):
    class AddressType(models.TextChoices):
        HOME = "home", _("Home")
        WORK = "work", _("Work")
        OTHER = "other", _("Other")

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    address_type = models.CharField(_("type"), max_length=10, choices=AddressType.choices, default=AddressType.HOME)
    full_name = models.CharField(_("full name"), max_length=150)
    phone_number = models.CharField(_("phone number"), max_length=20, validators=[phone_validator])
    line1 = models.CharField(_("address line 1"), max_length=255)
    line2 = models.CharField(_("address line 2"), max_length=255, blank=True)
    city = models.CharField(_("city"), max_length=100)
    state = models.CharField(_("state"), max_length=100)
    postal_code = models.CharField(_("PIN / postal code"), max_length=12)
    country = models.CharField(_("country"), max_length=80, default="India")
    is_default = models.BooleanField(_("default address"), default=False)

    class Meta:
        ordering = ["-is_default", "-updated_at"]
        verbose_name = _("address")
        verbose_name_plural = _("addresses")

    def __str__(self):
        return f"{self.full_name}, {self.line1}, {self.city}"

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if not self.pk and not Address.objects.filter(user=self.user).exists():
                self.is_default = True  # first address becomes the default
            if self.is_default:
                Address.objects.filter(user=self.user, is_default=True).exclude(pk=self.pk).update(is_default=False)
            super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("accounts:address_update", args=[self.pk])

    @property
    def lines(self):
        parts = [self.line1, self.line2, f"{self.city}, {self.state} {self.postal_code}", self.country]
        return [p for p in parts if p]
