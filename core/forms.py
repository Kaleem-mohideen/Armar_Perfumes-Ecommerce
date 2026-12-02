from django import forms
from django.forms.renderers import TemplatesSetting
from django.utils.translation import gettext_lazy as _

from .models import ContactMessage, NewsletterSubscriber


class LuxeFormRenderer(TemplatesSetting):
    """
    Project-wide form renderer: ``{{ form }}`` and ``{{ field.as_field_group }}``
    use the design-system templates in ``templates/components/forms/``.
    """

    form_template_name = "components/forms/form.html"
    field_template_name = "components/forms/field.html"


class StyledFormMixin:
    """Adds design-system CSS classes and sensible attributes to every widget."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            css = widget.attrs.get("class", "")
            if isinstance(widget, (forms.CheckboxInput,)):
                widget.attrs["class"] = f"{css} check__input".strip()
            elif isinstance(widget, (forms.RadioSelect, forms.CheckboxSelectMultiple)):
                widget.attrs["class"] = f"{css} choice__input".strip()
            elif isinstance(widget, forms.Select):
                widget.attrs["class"] = f"{css} input select".strip()
            else:
                widget.attrs["class"] = f"{css} input".strip()
            if isinstance(widget, forms.Textarea):
                widget.attrs.setdefault("rows", 4)


class NewsletterForm(StyledFormMixin, forms.Form):
    email = forms.EmailField(
        label=_("Email address"),
        widget=forms.EmailInput(attrs={"placeholder": _("Your email address"), "autocomplete": "email"}),
    )

    def save(self, source=""):
        email = self.cleaned_data["email"].lower()
        subscriber, created = NewsletterSubscriber.objects.get_or_create(
            email=email, defaults={"source": source}
        )
        if not created and not subscriber.is_active:
            subscriber.is_active = True
            subscriber.save(update_fields=["is_active", "updated_at"])
            created = True
        return subscriber, created


class ContactForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ["name", "email", "phone", "topic", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel"}),
            "message": forms.Textarea(attrs={"rows": 5}),
        }


class IndianAddressMixin:
    """
    State becomes a dropdown of every Indian state & UT (pre-selected from the PIN
    as the customer types); PIN codes are validated. Country is fixed to India.
    """

    def __init__(self, *args, **kwargs):
        import json

        from django.core.validators import RegexValidator

        from .india import PIN_PREFIXES, STATE_CHOICES

        super().__init__(*args, **kwargs)
        if "state" in self.fields:
            self.fields["state"] = forms.ChoiceField(
                label=_("State / UT"), choices=STATE_CHOICES,
                widget=forms.Select(attrs={"class": "input select", "autocomplete": "address-level1", "data-state-select": ""}),
                initial=self.initial.get("state") or (self.instance.state if getattr(self, "instance", None) else ""),
            )
        if "postal_code" in self.fields:
            field = self.fields["postal_code"]
            field.label = _("PIN code")
            field.validators.append(RegexValidator(r"^[1-9][0-9]{5}$", _("Enter a valid 6-digit PIN code.")))
            field.widget.attrs.update({
                "inputmode": "numeric", "maxlength": 6, "pattern": "[1-9][0-9]{5}", "placeholder": _("6-digit PIN"),
                "data-pin-lookup": json.dumps(PIN_PREFIXES, separators=(",", ":")),
            })
            field.help_text = _("We'll select your state automatically.")
