from django.contrib import admin
from django.utils.html import format_html

from core.templatetags.core_tags import currency

from .models import Combo, ComboItem


class ComboItemInline(admin.TabularInline):
    model = ComboItem
    extra = 2
    autocomplete_fields = ("variant",)
    fields = ("variant", "quantity", "display_order")


@admin.register(Combo)
class ComboAdmin(admin.ModelAdmin):
    list_display = ("name", "items_summary", "regular", "combo_price", "saving", "is_active", "is_featured", "display_order")
    list_editable = ("is_active", "is_featured", "display_order")
    list_filter = ("is_active", "is_featured", "discount_type")
    search_fields = ("name", "items__variant__product__name")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ComboItemInline]
    readonly_fields = ("pricing_preview",)
    fieldsets = (
        (None, {"fields": ("name", "slug", "tagline", "description")}),
        ("Discount", {"fields": ("discount_type", "discount_value", "pricing_preview")}),
        ("Schedule & visibility", {"fields": ("is_active", "is_featured", "starts_at", "ends_at", "display_order")}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("items__variant__product")

    @admin.display(description="Items")
    def items_summary(self, obj):
        return ", ".join(f"{i.variant.product.name} {i.variant.label}" for i in obj.item_list) or "—"

    @admin.display(description="Regular")
    def regular(self, obj):
        return currency(obj.regular_price)

    @admin.display(description="Combo price")
    def combo_price(self, obj):
        return currency(obj.price)

    @admin.display(description="Saving")
    def saving(self, obj):
        return f"{currency(obj.savings)} ({obj.savings_percent}%)" if obj.item_list else "—"

    @admin.display(description="Price preview")
    def pricing_preview(self, obj):
        if not obj.pk or not obj.item_list:
            return "Add items and save to see the bundle price."
        return format_html('<s>{}</s> → <b style="font-size:1.2em">{}</b> &nbsp; customers save <b>{}</b> ({}%)',
                           currency(obj.regular_price), currency(obj.price), currency(obj.savings), obj.savings_percent)
