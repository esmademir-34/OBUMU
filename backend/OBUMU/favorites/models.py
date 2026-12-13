"""Favori restoranlar (OBUMU kararları, madde 2 ve 7).

Favori listesi yalnızca sahibine görünür; başkaları yalnızca bir restoranın
kaç kişi tarafından favorilendiğini (sayıyı) görebilir.
"""
from django.conf import settings
from django.db import models

from restaurants.models import Restaurant


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorites",
        verbose_name="Kullanıcı",
    )
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name="favorites",
        verbose_name="Restoran",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Eklenme")

    class Meta:
        verbose_name = "Favori"
        verbose_name_plural = "Favoriler"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "restaurant"], name="favorite_unique_user_restaurant"
            ),
        ]

    def __str__(self):
        return f"{self.user} ♥ {self.restaurant}"
