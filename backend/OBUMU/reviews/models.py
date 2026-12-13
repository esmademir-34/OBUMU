"""Puanlama ve yorumlar (OBUMU kararları, madde 5).

- Her yorumda 5 kategoride 1–5 puan bulunur.
- Kullanıcı aynı restorana farklı deneyimleri için birden fazla yorum yazabilir;
  eski yorumlar korunur.
- Her yoruma en fazla 5 fotoğraf eklenebilir.
- Restoranın puanı ve yorum sayısı yorumlardan otomatik hesaplanır (signals.py).
"""
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from restaurants.models import Restaurant

MAX_PHOTOS_PER_REVIEW = 5

# (alan adı, Türkçe etiket) — sıra kararlar belgesindeki sırayla aynı.
SCORE_FIELDS = (
    ("score_overall", "Genel memnuniyet"),
    ("score_taste", "Yemek lezzeti"),
    ("score_value", "Fiyat performansı"),
    ("score_service", "Hizmet kalitesi"),
    ("score_cleanliness", "Temizlik"),
)


def _score_field(label):
    return models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name=label,
    )


class Review(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Kullanıcı",
    )
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Restoran",
    )
    comment = models.TextField(max_length=2000, verbose_name="Yorum")

    score_overall = _score_field("Genel memnuniyet")
    score_taste = _score_field("Yemek lezzeti")
    score_value = _score_field("Fiyat performansı")
    score_service = _score_field("Hizmet kalitesi")
    score_cleanliness = _score_field("Temizlik")

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Oluşturulma")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Güncellenme")

    # Moderasyon (madde 6): kaldırılan yorum silinmez, gizlenir; puana sayılmaz.
    is_removed = models.BooleanField(
        default=False, db_index=True, verbose_name="Kaldırıldı",
        help_text="Yalnızca kurallara aykırıysa kaldırın. Olumsuz olması kaldırma "
                  "sebebi değildir.",
    )
    removed_at = models.DateTimeField(null=True, blank=True, verbose_name="Kaldırılma")

    class Meta:
        verbose_name = "Yorum"
        verbose_name_plural = "Yorumlar"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(**{f"{name}__gte": 1, f"{name}__lte": 5}),
                name=f"review_{name}_1_5",
            )
            for name, _ in SCORE_FIELDS
        ]

    @property
    def average_score(self):
        """Bu yorumun 5 kategorisinin ortalaması (2 ondalık)."""
        total = sum(getattr(self, name) for name, _ in SCORE_FIELDS)
        return (Decimal(total) / len(SCORE_FIELDS)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    def __str__(self):
        return f"{self.user} → {self.restaurant} ({self.average_score})"


class ReviewPhoto(models.Model):
    review = models.ForeignKey(
        Review,
        on_delete=models.CASCADE,
        related_name="photos",
        verbose_name="Yorum",
    )
    image = models.ImageField(upload_to="review_photos/", verbose_name="Fotoğraf")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Yorum fotoğrafı"
        verbose_name_plural = "Yorum fotoğrafları"
        ordering = ["id"]

    def __str__(self):
        return f"Fotoğraf #{self.pk} (yorum #{self.review_id})"
