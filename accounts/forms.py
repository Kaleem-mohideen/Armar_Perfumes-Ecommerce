from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserChangeForm,
    UserCreationForm,
)
from django.utils.translation import gettext_lazy as _

from core.forms import IndianAddressMixin, StyledFormMixin

from .models import Address

User = get_user_model()


# ---------------------------------------------------------------------------
# Admin forms
# ---------------------------------------------------------------------------
class AdminUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")


class AdminUserChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


# ---------------------------------------------------------------------------
# Storefront forms
# ---------------------------------------------------------------------------
class SignUpForm(StyledFormMixin, UserCreationForm):
    first_name = forms.CharField(label=_("First name"), max_length=150,
                                 widget=forms.TextInput(attrs={"autocomplete": "given-name"}))
    last_name = forms.CharField(label=_("Last name"), max_length=150, required=False,
                                widget=forms.TextInput(attrs={"autocomplete": "family-name"}))
    accepts_marketing = forms.BooleanField(
        label=_("Send me new launches, rituals and private offers"), required=False, initial=True,
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone_number", "accepts_marketing")
        widgets = {
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "phone_number": forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["phone_number"].help_text = _("Optional — for delivery updates.")
        self.fields["password1"].widget.attrs["data-password-strength"] = "true"
        self.fields["password1"].help_text = _("At least 8 characters. Avoid common words.")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(_("An account with this email already exists. Try signing in."))
        return email


class EmailAuthenticationForm(StyledFormMixin, AuthenticationForm):
    username = forms.EmailField(
        label=_("Email address"),
        widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}),
    )
    remember_me = forms.BooleanField(label=_("Keep me signed in"), required=False, initial=True)

    error_messages = {
        "invalid_login": _("That email and password don't match our records. Please try again."),
        "inactive": _("This account is inactive."),
    }


class ProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone_number", "date_of_birth", "accepts_marketing")
        widgets = {
            "date_of_birth": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }
        labels = {"accepts_marketing": _("Receive new launches and private offers by email")}

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(_("Another account already uses this email."))
        return email


class AddressForm(IndianAddressMixin, StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Address
        fields = ("full_name", "phone_number", "line1", "line2", "postal_code", "city", "state",
                  "address_type", "is_default")
        widgets = {
            "full_name": forms.TextInput(attrs={"autocomplete": "name"}),
            "phone_number": forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel"}),
            "line1": forms.TextInput(attrs={"autocomplete": "address-line1", "placeholder": _("House no., building, street")}),
            "line2": forms.TextInput(attrs={"autocomplete": "address-line2", "placeholder": _("Area, landmark (optional)")}),
            "city": forms.TextInput(attrs={"autocomplete": "address-level2"}),
            "state": forms.TextInput(attrs={"autocomplete": "address-level1"}),
            "postal_code": forms.TextInput(attrs={"autocomplete": "postal-code", "inputmode": "numeric"}),
            "address_type": forms.RadioSelect,
        }


class NewPasswordMustDifferMixin:
    """Reject a "new" password that is identical to the current one."""

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("new_password1")
        if password and self.user.has_usable_password() and self.user.check_password(password) \
                and "new_password2" not in self.errors:
            self.add_error("new_password2", forms.ValidationError(
                _("Your new password must be different from your current password."), code="password_reused"))
        return cleaned


class StyledPasswordChangeForm(NewPasswordMustDifferMixin, StyledFormMixin, PasswordChangeForm):
    pass


class StyledPasswordResetForm(StyledFormMixin, PasswordResetForm):
    pass


class StyledSetPasswordForm(NewPasswordMustDifferMixin, StyledFormMixin, SetPasswordForm):
    pass
