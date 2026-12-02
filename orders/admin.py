from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product", "variant", "product_name", "variant_label", "sku", "unit_price", "quantity")
    can_delete = False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("number", "full_name", "email", "total", "status", "payment_method", "payment_status", "created_at")
    list_filter = ("status", "payment_method", "payment_status", "is_gift", "created_at")
    list_editable = ("status", "payment_status")
    search_fields = ("number", "email", "full_name", "phone_number")
    readonly_fields = ("number", "subtotal", "shipping_cost", "discount", "discount_note", "total", "created_at", "updated_at")
    date_hierarchy = "created_at"
    inlines = [OrderItemInline]
    autocomplete_fields = ("user",)
    fieldsets = (
        (None, {"fields": ("number", "user", "status", "tracking_number")}),
        ("Payment", {"fields": ("payment_method", "payment_status", "subtotal", "shipping_cost", "discount", "discount_note", "total")}),
        ("Customer", {"fields": ("email", "phone_number", "full_name")}),
        ("Shipping address", {"fields": ("line1", "line2", "city", "state", "postal_code", "country")}),
        ("Extras", {"fields": ("is_gift", "gift_message", "notes")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )
