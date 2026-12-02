import re

from django import forms
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext

from core.forms import StyledFormMixin

from . import media as media_rules
from .models import Review, ReviewMedia


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    """A file field that accepts several files and returns a list."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single = super().clean
        if isinstance(data, (list, tuple)):
            return [single(item, initial) for item in data if item]
        return [single(data, initial)] if data else []


def _normalise(text):
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


class ReviewForm(StyledFormMixin, forms.ModelForm):
    rating = forms.TypedChoiceField(
        label=_("Your rating"), coerce=int,
        choices=[(i, i) for i in range(5, 0, -1)],
        widget=forms.RadioSelect(attrs={"class": "rating-input__radio"}),
        error_messages={"required": _("Please choose a star rating.")},
    )
    media = MultipleFileField(
        label=_("Add photos or a video"), required=False,
        help_text=_("Up to %(n)d files — JPG, PNG or WEBP photos (max 8 MB) and one MP4/MOV/WEBM video "
                    "(max 40 MB, 60 seconds).") % {"n": media_rules.MAX_FILES},
        widget=MultipleFileInput(attrs={"accept": media_rules.ACCEPT_ATTR, "data-review-files": "true"}),
    )
    remove_media = forms.ModelMultipleChoiceField(
        queryset=ReviewMedia.objects.none(), required=False, widget=forms.CheckboxSelectMultiple,
    )

    class Meta:
        model = Review
        fields = ("rating", "title", "body")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": _("Sum it up in a few words"), "maxlength": 120}),
            "body": forms.Textarea(attrs={"rows": 4, "minlength": 20, "maxlength": 2000,
                                          "placeholder": _("How does it open, dry down and last on you?")}),
        }
        error_messages = {"body": {"required": _("Please write a few words about the fragrance.")}}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.existing_media = list(self.instance.media.all()) if self.instance.pk else []
        self.fields["remove_media"].queryset = (
            ReviewMedia.objects.filter(review=self.instance) if self.instance.pk else ReviewMedia.objects.none())
        self.media_kinds = []

    def clean_body(self):
        body = (self.cleaned_data.get("body") or "").strip()
        if len(body) < 20:
            raise forms.ValidationError(_("Please write at least 20 characters so others can learn from your "
                                          "experience."), code="too_short")
        return body

    def clean_media(self):
        files = self.cleaned_data.get("media") or []
        errors = []
        kinds = []
        for upload in files:
            try:
                kinds.append(media_rules.validate_upload(upload))
            except forms.ValidationError as exc:
                errors.extend(exc.messages)
        if errors:
            raise forms.ValidationError(errors)
        self.media_kinds = kinds
        return files

    def clean(self):
        cleaned = super().clean()
        removed = {m.pk for m in cleaned.get("remove_media") or []}
        kept = [m for m in self.existing_media if m.pk not in removed]
        new_kinds = self.media_kinds if "media" not in self.errors else []
        total = len(kept) + len(new_kinds)
        if total > media_rules.MAX_FILES:
            self.add_error("media", ngettext(
                "You can attach up to %(max)d file — remove %(extra)d to continue.",
                "You can attach up to %(max)d files — remove %(extra)d to continue.", media_rules.MAX_FILES)
                % {"max": media_rules.MAX_FILES, "extra": total - media_rules.MAX_FILES})
        videos = sum(1 for m in kept if m.is_video) + new_kinds.count("video")
        if videos > media_rules.MAX_VIDEOS:
            self.add_error("media", _("Only one video per review, please."))

        # Same words pasted onto several products make reviews less trustworthy.
        body = cleaned.get("body")
        if body and self.user is not None:
            others = Review.objects.filter(user=self.user).exclude(pk=self.instance.pk).values_list("body", flat=True)
            if any(_normalise(text) == _normalise(body) for text in others):
                self.add_error("body", forms.ValidationError(
                    _("You've already posted this exact review for another fragrance — tell us how this one "
                      "wears on you."), code="duplicate_text"))
        # Nothing changed? Don't re-save (guards against double-submits of an edit).
        if self.instance.pk and not self.errors and not cleaned.get("media") and not removed and (
                cleaned.get("rating") == self.instance.rating
                and (cleaned.get("title") or "") == self.instance.title
                and _normalise(body) == _normalise(self.instance.body)):
            self.unchanged = True
        return cleaned

    unchanged = False

    def save_media(self, review):
        """Delete removed files and store new ones (images re-encoded, videos renamed)."""
        for item in self.cleaned_data.get("remove_media") or []:
            item.delete()
        order = review.media.count()
        for upload, kind in zip(self.cleaned_data.get("media") or [], self.media_kinds):
            order += 1
            if kind == "image":
                full, thumb, width, height = media_rules.process_image(upload)
                item = ReviewMedia(review=review, kind=ReviewMedia.Kind.IMAGE, width=width, height=height,
                                   display_order=order)
                item.file.save(full.name, full, save=False)
                item.thumbnail.save(thumb.name, thumb, save=False)
                item.save()
            else:
                item = ReviewMedia(review=review, kind=ReviewMedia.Kind.VIDEO, display_order=order)
                upload.seek(0)
                item.file.save(media_rules.video_filename(upload), upload, save=False)
                item.save()
