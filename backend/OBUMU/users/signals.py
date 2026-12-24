"""Profil fotoğrafı dosyasını hesapla birlikte siler (kendisi ya da yönetici silsin)
ve hesabın bir kez etkinleştiğini kaydeder (bkz. UserProfile.was_activated)."""
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import UserProfile


@receiver(post_delete, sender=UserProfile)
def delete_profile_photo_file(sender, instance, **kwargs):
    if instance.profile_photo:
        storage, name = instance.profile_photo.storage, instance.profile_photo.name
        # robust: bir dosya silinemezse hata günlüğe yazılır, diğerleri yine silinir.
        transaction.on_commit(lambda: storage.delete(name), robust=True)


@receiver(post_save, sender=User)
def remember_activation(sender, instance, **kwargs):
    if instance.is_active:
        UserProfile.objects.filter(user=instance, was_activated=False).update(
            was_activated=True)


@receiver(post_save, sender=UserProfile)
def remember_activation_of_new_profile(sender, instance, created, **kwargs):
    # Profili sonradan açılan (yöneticinin eklediği) etkin hesaplar.
    if created and instance.user.is_active:
        UserProfile.objects.filter(pk=instance.pk).update(was_activated=True)
