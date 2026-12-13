"""İstatistikler (OBUMU kararları, madde 12): gerçek kayıtlardan hesaplanır,
uydurma veya sabit sayı kullanılmaz."""
from django.conf import settings
from django.db import models

from restaurants.models import Restaurant


class SiteVisit(models.Model):
    """Bir ziyaret. Frontend sayfa açılışında bir kez bildirir.

    visitor_id (tarayıcıda saklanan rastgele kimlik) verilirse aynı ziyaretçi
    aynı gün yalnızca bir kez sayılır; kişisel bilgi tutulmaz.
    """

    visitor_id = models.CharField(max_length=64, blank=True, db_index=True)
    date = models.DateField(db_index=True, verbose_name="Tarih")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Site ziyareti"
        verbose_name_plural = "Site ziyaretleri"
        constraints = [
            models.UniqueConstraint(
                fields=["visitor_id", "date"],
                condition=~models.Q(visitor_id=""),
                name="sitevisit_unique_visitor_per_day",
            ),
        ]


class RestaurantClick(models.Model):
    """Restoran kartına bir tıklama (madde 12)."""

    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name="clicks",
        verbose_name="Restoran",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Kullanıcı (girişliyse)",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Restoran kartı tıklaması"
        verbose_name_plural = "Restoran kartı tıklamaları"
