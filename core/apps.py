from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "Site & content"

    def ready(self):
        from django.db.models.signals import post_delete, post_save

        from .hero import clear_hero_cache
        from .models import HeroSlide

        post_save.connect(clear_hero_cache, sender=HeroSlide, dispatch_uid="hero-cache-save")
        post_delete.connect(clear_hero_cache, sender=HeroSlide, dispatch_uid="hero-cache-delete")
