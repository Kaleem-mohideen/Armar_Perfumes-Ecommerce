from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import ReviewMedia


@receiver(post_delete, sender=ReviewMedia, dispatch_uid="reviews.delete_media_files")
def delete_media_files(sender, instance, **kwargs):
    """Remove the stored files when a photo / video (or its review) is deleted."""
    for field in (instance.file, instance.thumbnail):
        if field and field.name:
            field.storage.delete(field.name)
