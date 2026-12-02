from django.contrib import admin
from django.utils.html import format_html

from .models import Review, ReviewMedia


class ReviewMediaInline(admin.TabularInline):
    model = ReviewMedia
    extra = 0
    fields = ("preview", "kind", "file", "display_order")
    readonly_fields = ("preview", "kind", "file")

    def has_add_permission(self, request, obj=None):
        return False  # customers upload through the storefront (validated & re-encoded there)

    @admin.display(description="Preview")
    def preview(self, obj):
        if not obj.pk:
            return "—"
        if obj.is_video:
            return format_html('<video src="{}" width="120" controls preload="metadata"></video>', obj.file.url)
        return format_html('<a href="{}" target="_blank"><img src="{}" width="80" height="80" '
                           'style="object-fit:cover;border-radius:6px"></a>', obj.file.url, obj.thumb_url)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "title", "media_count", "is_verified_purchase", "is_approved",
                    "created_at")
    list_filter = ("rating", "is_approved", "is_verified_purchase")
    list_editable = ("is_approved",)
    search_fields = ("product__name", "user__email", "title", "body")
    list_select_related = ("product", "user")
    inlines = [ReviewMediaInline]
    actions = ["approve", "hide"]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("media")

    @admin.display(description="Photos / videos")
    def media_count(self, obj):
        return len(obj.media.all()) or "—"

    @admin.action(description="Approve selected reviews")
    def approve(self, request, queryset):
        queryset.update(is_approved=True)

    @admin.action(description="Hide selected reviews")
    def hide(self, request, queryset):
        queryset.update(is_approved=False)
