"""Hesap silinince (kendisi ya da yönetici silsin) profil fotoğrafı dosyasını siler."""
from django.db import transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import UserProfile


@receiver(post_delete, sender=UserProfile)
def delete_profile_photo_file(sender, instance, **kwargs):
    if instance.profile_photo:
        storage, name = instance.profile_photo.storage, instance.profile_photo.name
        # robust: bir dosya silinemezse hata günlüğe yazılır, diğerleri yine silinir.
        transaction.on_commit(lambda: storage.delete(name), robust=True)
