from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.utils.translation import gettext_lazy as _

from accounts.models import phone_validator
from core.forms import IndianAddressMixin, StyledFormMixin

from .models import Order


class CheckoutForm(IndianAddressMixin, StyledFormMixin, forms.ModelForm):
    phone_number = forms.CharField(label=_("Phone number"), validators=[phone_validator],
                                   widget=forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel"}))
    save_address = forms.BooleanField(label=_("Save this address to my account"), required=False, initial=True)
    # Guests only — optional account creation at checkout
    create_account = forms.BooleanField(
        label=_("Create an account for faster checkout & order tracking"), required=False,
        widget=forms.CheckboxInput(attrs={"data-create-account": "true"}),
    )
    password = forms.CharField(
        label=_("Choose a password"), required=False, strip=False,
        help_text=_("At least 8 characters. Avoid common words."),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password", "data-password-strength": "true"}),
    )

    class Meta:
        model = Order
        fields = ("email", "phone_number", "full_name", "line1", "line2", "postal_code", "city", "state",
                  "is_gift", "gift_message", "notes", "payment_method")
        widgets = {
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "full_name": forms.TextInput(attrs={"autocomplete": "name"}),
            "line1": forms.TextInput(attrs={"autocomplete": "address-line1", "placeholder": _("House no., building, street")}),
            "line2": forms.TextInput(attrs={"autocomplete": "address-line2", "placeholder": _("Area, landmark (optional)")}),
            "city": forms.TextInput(attrs={"autocomplete": "address-level2"}),
            "state": forms.TextInput(attrs={"autocomplete": "address-level1"}),
            "postal_code": forms.TextInput(attrs={"autocomplete": "postal-code", "inputmode": "numeric"}),
            "gift_message": forms.TextInput(attrs={"placeholder": _("A few words for the lucky recipient")}),
            "notes": forms.Textarea(attrs={"rows": 2, "placeholder": _("Delivery instructions (optional)")}),
            "payment_method": forms.RadioSelect,
        }
        labels = {"is_gift": _("This is a gift — add luxury gift wrap (complimentary)")}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user and user.is_authenticated:
            del self.fields["create_account"]
            del self.fields["password"]
        else:
            del self.fields["save_address"]
        self.fields["payment_method"].initial = Order.PaymentMethod.COD

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("create_account"):
            cleaned["password"] = ""
            return cleaned
        email, password = cleaned.get("email"), cleaned.get("password")
        if email and get_user_model().objects.filter(email__iexact=email).exists():
            self.add_error("email", forms.ValidationError(
                _("An account with this email already exists — sign in to use it, or untick "
                  "“Create an account” to check out as a guest."), code="account_exists"))
        if not password:
            self.add_error("password", forms.ValidationError(_("Choose a password for your new account."),
                                                             code="required"))
        elif email:
            first, _sep, last = (cleaned.get("full_name") or "").partition(" ")
            probe = get_user_model()(email=email, first_name=first, last_name=last)
            try:
                validate_password(password, user=probe)
            except forms.ValidationError as exc:
                self.add_error("password", exc)
        return cleaned

    def clean_payment_method(self):
        method = self.cleaned_data["payment_method"]
        if method != Order.PaymentMethod.COD:
            raise forms.ValidationError(_("Online payment is coming soon. Please choose cash on delivery."))
        return method


class TrackOrderForm(StyledFormMixin, forms.Form):
    number = forms.CharField(label=_("Order number"), max_length=20,
                             widget=forms.TextInput(attrs={"placeholder": "AF-XXXXXXXX", "autocapitalize": "characters"}))
    email = forms.EmailField(label=_("Email used at checkout"),
                             widget=forms.EmailInput(attrs={"autocomplete": "email"}))

    def clean_number(self):
        return self.cleaned_data["number"].strip().upper()
