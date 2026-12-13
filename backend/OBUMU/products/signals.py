"""Restoranın ortalama fiyatını menüsünden otomatik hesaplar.

"En uygun fiyatlı" sıralaması bu değere göre yapılır. Satışta olan
ürünlerin fiyat ortalamasıdır; menüsü olmayan restoranda boş (null) kalır.
"""
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Avg
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from restaurants.models import Restaurant

from .models import MenuItem


def recalculate_average_price(restaurant_id):
    average = MenuItem.objects.filter(
        restaurant_id=restaurant_id, is_available=True
    ).aggregate(value=Avg("price"))["value"]

    if average is not None:
        average = Decimal(average).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    Restaurant.objects.filter(pk=restaurant_id).update(average_price=average)


@receiver(post_save, sender=MenuItem)
@receiver(post_delete, sender=MenuItem)
def update_price_on_menu_change(sender, instance, **kwargs):
    recalculate_average_price(instance.restaurant_id)
