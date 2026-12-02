from django import forms
from django.contrib import admin
from django.db.models import Count, Prefetch, Sum
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe

from .models import Category, Note, NoteFamily, Product, ProductMedia, ProductNote, ProductVariant
from .notes_library import OCCASIONS, SEASONS
from .widgets import ColorInput, IconPickerWidget


def icon_html(url, tint, size=34):
    return format_html(
        '<span style="display:inline-grid;place-items:center;width:{0}px;height:{0}px;border-radius:50%;'
        'background:#fff;box-shadow:inset 0 0 0 1px {1}55"><img src="{2}" style="width:72%;height:72%"></span>',
        size, tint, url,
    )


# ---------------------------------------------------------------------------
# Collections
# ---------------------------------------------------------------------------
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "tagline", "is_active", "display_order")
    list_editable = ("is_active", "display_order")
    list_filter = ("is_active",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}


# ---------------------------------------------------------------------------
# Notes library
# ---------------------------------------------------------------------------
class NoteFamilyForm(forms.ModelForm):
    class Meta:
        model = NoteFamily
        fields = "__all__"
        widgets = {"icon": IconPickerWidget, "color": ColorInput, "description": forms.TextInput(attrs={"size": 70})}


@admin.register(NoteFamily)
class NoteFamilyAdmin(admin.ModelAdmin):
    form = NoteFamilyForm
    list_display = ("preview", "name", "swatch", "description", "note_count", "display_order")
    list_display_links = ("preview", "name")
    list_editable = ("display_order",)
    search_fields = ("name",)
    prepopulated_fields = {"slug": ("name",)}

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_notes=Count("notes"))

    @admin.display(description="Icon")
    def preview(self, obj):
        return icon_html(obj.icon_url, obj.color)

    @admin.display(description="Colour")
    def swatch(self, obj):
        return format_html('<span style="display:inline-block;width:46px;height:18px;border-radius:9px;background:{}"></span>', obj.color)

    @admin.display(description="Notes", ordering="_notes")
    def note_count(self, obj):
        return obj._notes


class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = "__all__"
        widgets = {
            "icon": IconPickerWidget,
            "color": forms.TextInput(attrs={"placeholder": "#D8708C — optional", "size": 14}),
            "description": forms.TextInput(attrs={"size": 70}),
        }


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    form = NoteForm
    list_display = ("photo_thumb", "preview", "name", "family", "description", "product_count")
    readonly_fields = ("photo_preview",)
    list_display_links = ("photo_thumb", "name")
    list_filter = ("family",)
    search_fields = ("name", "description")
    list_select_related = ("family",)
    prepopulated_fields = {"slug": ("name",)}
    fieldsets = (
        (None, {"fields": ("name", "slug", "family", "description")}),
        ("Appearance", {"fields": ("photo_preview", "photo", "icon", "custom_icon", "color"),
                        "description": "Customers see the photo. Pick an icon (its built-in photo is used automatically) "
                                       "or upload your own photo. Empty icon/colour = use the family's."}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_products=Count("product_notes__product", distinct=True))

    @admin.display(description="Icon")
    def preview(self, obj):
        return icon_html(obj.icon_url, obj.tint)

    @admin.display(description="Photo")
    def photo_thumb(self, obj):
        url = obj.photo_url
        return format_html('<img src="{}" style="width:40px;height:40px;border-radius:50%;object-fit:cover">', url) if url else "—"

    @admin.display(description="Current photo")
    def photo_preview(self, obj):
        url = obj.photo_url if obj.pk else ""
        return format_html('<img src="{}" style="width:120px;height:120px;border-radius:50%;object-fit:cover;box-shadow:0 4px 14px #0002">', url) if url else "—"

    @admin.display(description="Used in", ordering="_products")
    def product_count(self, obj):
        return obj._products


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------
class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1
    fields = ("label", "volume_ml", "price", "compare_at_price", "stock_quantity", "is_active")


class ProductMediaInline(admin.TabularInline):
    model = ProductMedia
    extra = 1
    fields = ("preview", "media_type", "image", "video", "alt_text", "is_primary", "display_order")
    readonly_fields = ("preview",)

    @admin.display(description="Preview")
    def preview(self, obj):
        if obj.pk and obj.image:
            return format_html('<img src="{}" style="height:56px;border-radius:6px">', obj.image.url)
        return "—"


class ProductNoteInline(admin.TabularInline):
    model = ProductNote
    extra = 1
    fields = ("icon", "layer", "note", "intensity", "display_order")
    readonly_fields = ("icon",)
    autocomplete_fields = ("note",)
    verbose_name = "note"
    verbose_name_plural = "Fragrance pyramid — top, heart & base notes"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("note__family")

    @admin.display(description="")
    def icon(self, obj):
        return icon_html(obj.note.icon_url, obj.note.tint, 30) if obj.pk else ""


class ProductAdminForm(forms.ModelForm):
    seasons = forms.MultipleChoiceField(choices=SEASONS, required=False, widget=forms.CheckboxSelectMultiple,
                                        label="Best seasons")
    occasions = forms.MultipleChoiceField(choices=OCCASIONS, required=False, widget=forms.CheckboxSelectMultiple,
                                          label="Occasions")

    class Meta:
        model = Product
        fields = "__all__"


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductAdminForm
    list_display = ("name", "category", "concentration", "scent_profile", "gender", "note_icons", "stock",
                    "is_active", "is_featured", "is_bestseller")
    list_editable = ("is_active", "is_featured", "is_bestseller")
    list_filter = ("category", "concentration", "scent_profile", "gender", "is_active", "is_featured", "is_bestseller")
    search_fields = ("name", "sku", "description", "product_notes__note__name")
    prepopulated_fields = {"slug": ("name",)}
    list_select_related = ("category",)
    inlines = [ProductNoteInline, ProductVariantInline, ProductMediaInline]
    readonly_fields = ("scent_preview",)
    fieldsets = (
        (None, {"fields": ("name", "slug", "sku", "category", "short_description", "description")}),
        ("Fragrance profile", {"fields": ("concentration", "scent_profile", "gender", "longevity", "projection",
                                          "seasons", "occasions")}),
        ("Customer preview", {"fields": ("scent_preview",),
                              "description": "Main accords are calculated from the notes below (intensity × layer). Save to refresh."}),
        ("Visibility", {"fields": ("is_active", "is_featured", "is_bestseller")}),
    )

    def get_queryset(self, request):
        return (
            super().get_queryset(request)
            .annotate(_stock=Sum("variants__stock_quantity"))
            .prefetch_related(Prefetch("product_notes", queryset=ProductNote.objects.select_related("note__family")))
        )

    @admin.display(description="Stock", ordering="_stock")
    def stock(self, obj):
        return obj._stock or 0

    @admin.display(description="Key notes")
    def note_icons(self, obj):
        return format_html_join("", "{}", ((icon_html(n.icon_url, n.tint, 26),) for n in obj.key_notes)) or "—"

    @admin.display(description="What customers see")
    def scent_preview(self, obj):
        if not obj.pk or not obj.layered_notes:
            return "Add notes below and save to see the scent pyramid and accords."
        tiers = format_html_join("", '<div style="margin:4px 0"><b style="display:inline-block;width:90px">{}</b>{}</div>', (
            (tier["label"], format_html_join(" ", "{}", ((format_html('<span title="{}">{}</span>', pn.note.name,
                                                                      icon_html(pn.note.icon_url, pn.note.tint, 30)),) for pn in tier["notes"])))
            for tier in obj.pyramid
        ))
        accords = format_html_join("", (
            '<div style="display:flex;align-items:center;gap:8px;margin:3px 0"><img src="{}" width="22">'
            '<span style="width:130px">{}</span><span style="height:12px;width:{}px;border-radius:6px;background:{}"></span>'
            '<small>{}%</small></div>'
        ), ((a["family"].icon_url, a["family"].name, a["percent"] * 2.6, a["family"].color, a["percent"]) for a in obj.accords))
        return format_html('<div style="display:grid;gap:14px">{}<div>{}</div></div>', tiers, mark_safe(accords))


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ("product", "label", "volume_ml", "price", "compare_at_price", "stock_quantity", "is_active")
    list_editable = ("price", "stock_quantity", "is_active")
    list_filter = ("is_active",)
    search_fields = ("product__name", "label")
    list_select_related = ("product",)
