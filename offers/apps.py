from django.apps import AppConfig


class OffersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "offers"
    verbose_name = "Combo offers"

    def ready(self):
        from django.db.models.signals import post_delete, post_save

        from .models import Combo, ComboItem
        from .services import clear_offers_cache

        for model in (Combo, ComboItem):
            post_save.connect(clear_offers_cache, sender=model, dispatch_uid=f"offers-cache-save-{model.__name__}")
            post_delete.connect(clear_offers_cache, sender=model, dispatch_uid=f"offers-cache-delete-{model.__name__}")
