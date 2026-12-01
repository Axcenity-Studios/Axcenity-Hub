"""Signal receivers for reports."""

from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import BugPhoto


@receiver(post_delete, sender=BugPhoto)
def delete_photo_files(sender, instance: BugPhoto, **kwargs) -> None:
    """A deleted photo (with its report, comment or project) takes its files with it."""
    for field in (instance.image, instance.thumb):
        if field:
            field.storage.delete(field.name)
