"""Signal receivers for the forums."""

from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Attachment


@receiver(post_delete, sender=Attachment)
def delete_attachment_files(sender, instance: Attachment, **kwargs) -> None:
    """A deleted attachment (with its post, or its author's account) takes its files with it."""
    for field in (instance.file, instance.thumb):
        if field:
            field.storage.delete(field.name)
