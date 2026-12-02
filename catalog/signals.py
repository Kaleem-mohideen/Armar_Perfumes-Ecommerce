from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Category, Note, NoteFamily, Product, ProductMedia, ProductNote
from .navigation import clear_navigation_cache


@receiver([post_save, post_delete], sender=Category)
@receiver([post_save, post_delete], sender=Product)
@receiver([post_save, post_delete], sender=ProductMedia)
@receiver([post_save, post_delete], sender=ProductNote)
@receiver([post_save, post_delete], sender=Note)
@receiver([post_save, post_delete], sender=NoteFamily)
def refresh_menu(sender, **kwargs):
    from core.hero import clear_hero_cache

    clear_navigation_cache()
    clear_hero_cache()
