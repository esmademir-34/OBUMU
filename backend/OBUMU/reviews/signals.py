"""Yorum eklenince/değişince/silinince restoranın puanını yeniden hesaplar.

Sinyal kullanıldığı için API, yönetici paneli ve ileride moderasyon
silmeleri aynı hesaplamadan geçer; puan elle değiştirilmez.
"""
from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.db.models import Avg, Count, F
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from restaurants.models import Restaurant

from .models import SCORE_FIELDS, Review, ReviewPhoto


def recalculate_restaurant_rating(restaurant_id):
    """Restoran puanı = yorumların (5 kategori ortalamasının) ortalaması."""
    score_sum = sum((F(name) for name, _ in SCORE_FIELDS[1:]), F(SCORE_FIELDS[0][0]))

    stats = Review.objects.filter(restaurant_id=restaurant_id, is_removed=False).aggregate(
        total=Count("id"),
        average=Avg(score_sum * 1.0 / len(SCORE_FIELDS)),
    )

    average = stats["average"]
    rating = (
        Decimal(str(average)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if average is not None
        else Decimal("0")
    )

    Restaurant.objects.filter(pk=restaurant_id).update(
        average_rating=rating, total_reviews=stats["total"]
    )


@receiver(post_save, sender=Review)
@receiver(post_delete, sender=Review)
def update_rating_on_review_change(sender, instance, **kwargs):
    recalculate_restaurant_rating(instance.restaurant_id)


@receiver(post_delete, sender=ReviewPhoto)
def delete_photo_file(sender, instance, **kwargs):
    # Dosya, veritabanı işlemi kesinleşince silinir; işlem geri alınırsa kalır.
    if instance.image:
        storage, name = instance.image.storage, instance.image.name
        # robust: bir dosya silinemezse hata günlüğe yazılır, diğerleri yine silinir.
        transaction.on_commit(lambda: storage.delete(name), robust=True)
