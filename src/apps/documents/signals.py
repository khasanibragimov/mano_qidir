from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Document, IndexState


@receiver(post_delete, sender=Document)
def cleanup_deleted_document(sender, instance, **kwargs):
    IndexState.bump()
    storage, name = instance.file.storage, instance.file.name
    # Tranzaksiya bekor bo'lsa, fayl ham joyida qolishi kerak
    transaction.on_commit(lambda: storage.delete(name))
