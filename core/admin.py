from django.contrib import admin

from django.utils.html import format_html

from .models import ContactMessage, HeroSlide, NewsletterSubscriber


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ("email", "is_active", "source", "created_at")
    list_filter = ("is_active", "source")
    search_fields = ("email",)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "topic", "is_resolved", "created_at")
    list_filter = ("topic", "is_resolved")
    list_editable = ("is_resolved",)
    search_fields = ("name", "email", "message")
    readonly_fields = ("created_at", "updated_at")


@admin.register(HeroSlide)
class HeroSlideAdmin(admin.ModelAdmin):
    list_display = ("preview", "title", "link_type", "button_label", "is_active", "display_order")
    list_display_links = ("preview", "title")
    list_editable = ("is_active", "display_order")
    autocomplete_fields = ("category", "product")
    fieldsets = (
        ("Text", {"fields": ("eyebrow", "title", "highlight", "subtitle", "text_theme", "align")}),
        ("Images", {"fields": ("image", "mobile_image", "image_alt")}),
        ("Buttons", {"fields": ("button_label", "link_type", "category", "product", "custom_path", "secondary_label")}),
        ("Visibility", {"fields": ("is_active", "display_order")}),
    )

    @admin.display(description="Image")
    def preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:48px;width:86px;object-fit:cover;border-radius:6px">', obj.image.url)
        return "—"
