"""Kampanyalar ve sponsorluk (OBUMU kararları, madde 10 ve 11).

Kampanya: işletme oluşturur → yönetici onaylar → başlangıç saatinde görünür,
bitiş saatinde kendiliğinden kalkar (yayında olup olmadığı her istekte
saatten hesaplanır; zamanlanmış iş gerekmez). Yönetici erken kaldırabilir.

Sponsorluk: işletme başvurur → yönetici onaylar → restoran "Öne Çıkanlar"da
"Sponsorlu" etiketiyle görünür. Sponsorluk puanı ve normal sıralamayı
etkilemez. İlk sürümde ücretsizdir.
"""
from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from restaurants.models import Restaurant


class ReviewedRequest(models.Model):
    """Yönetici onayından geçen başvuruların ortak alanları."""

    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"

    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.CASCADE, related_name="+", verbose_name="Restoran"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        related_name="+", verbose_name="Gönderen hesap",
    )
    admin_note = models.TextField(blank=True, verbose_name="Yönetici notu")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+", verbose_name="İnceleyen",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name="İncelenme")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Gönderilme")

    class Meta:
        abstract = True
        ordering = ["-created_at", "-id"]


class Campaign(ReviewedRequest):
    STATUS_REMOVED = "removed"
    STATUS_CHOICES = [
        ("pending", "Onay bekliyor"),
        ("approved", "Onaylandı"),
        ("rejected", "Reddedildi"),
        ("removed", "Yönetici kaldırdı"),
    ]

    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.CASCADE, related_name="campaigns",
        verbose_name="Restoran",
    )
    title = models.CharField(max_length=120, verbose_name="Başlık")
    description = models.TextField(max_length=1000, blank=True, verbose_name="Açıklama")
    image = models.ImageField(upload_to="campaigns/", blank=True, null=True,
                              verbose_name="Görsel")
    starts_at = models.DateTimeField(verbose_name="Başlangıç")
    ends_at = models.DateTimeField(verbose_name="Bitiş")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending",
                              db_index=True, verbose_name="Durum")
    removed_at = models.DateTimeField(null=True, blank=True, verbose_name="Kaldırılma")

    class Meta(ReviewedRequest.Meta):
        verbose_name = "Kampanya"
        verbose_name_plural = "Kampanyalar"
        constraints = [
            models.CheckConstraint(condition=Q(ends_at__gt=models.F("starts_at")),
                                   name="campaign_ends_after_start"),
        ]

    @classmethod
    def live_q(cls, now=None):
        now = now or timezone.now()
        return Q(status="approved", starts_at__lte=now, ends_at__gt=now,
                 restaurant__is_active=True)

    @property
    def is_live(self):
        now = timezone.now()
        return (self.status == "approved" and self.starts_at <= now < self.ends_at
                and self.restaurant.is_active)

    def __str__(self):
        return f"{self.restaurant}: {self.title}"


class SponsorApplication(ReviewedRequest):
    STATUS_CHOICES = [
        ("pending", "Bekliyor"),
        ("approved", "Onaylandı"),
        ("rejected", "Reddedildi"),
    ]

    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.CASCADE, related_name="sponsor_applications",
        verbose_name="Restoran",
    )
    message = models.TextField(max_length=1000, blank=True, verbose_name="Mesaj")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending",
                              db_index=True, verbose_name="Durum")

    class Meta(ReviewedRequest.Meta):
        verbose_name = "Sponsor başvurusu"
        verbose_name_plural = "Sponsor başvuruları"

    def __str__(self):
        return f"{self.restaurant} ({self.get_status_display()})"


class Sponsorship(models.Model):
    restaurant = models.OneToOneField(
        Restaurant, on_delete=models.CASCADE, related_name="sponsorship",
        verbose_name="Restoran",
    )
    is_active = models.BooleanField(default=True, db_index=True, verbose_name="Aktif mi?")
    started_at = models.DateTimeField(default=timezone.now, verbose_name="Başlangıç")
    ended_at = models.DateTimeField(null=True, blank=True, verbose_name="Bitiş")

    class Meta:
        verbose_name = "Sponsorlu işletme"
        verbose_name_plural = "Sponsorlu işletmeler"
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.restaurant} ({'aktif' if self.is_active else 'bitti'})"
