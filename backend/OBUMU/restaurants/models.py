from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Restaurant(models.Model):

    name = models.CharField(
        max_length=150,
        verbose_name="Restoran adı"
    )

    description = models.TextField(
        blank=True,
        null=True,
        verbose_name="Açıklama"
    )

    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name="Telefon"
    )

    package_phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name="Paket servis telefonu"
    )

    address = models.TextField(
        verbose_name="Adres"
    )

    city = models.CharField(
        max_length=100,
        default="Mersin",
        verbose_name="Şehir"
    )

    district = models.CharField(
        max_length=100,
        default="Erdemli",
        verbose_name="İlçe"
    )

    latitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        blank=True,
        null=True,
        validators=[MinValueValidator(-90), MaxValueValidator(90)],
        verbose_name="Enlem"
    )

    longitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        blank=True,
        null=True,
        validators=[MinValueValidator(-180), MaxValueValidator(180)],
        verbose_name="Boylam"
    )

    average_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name="Ortalama fiyat"
    )

    # Çalışma saatleri şimdilik serbest metindir (kaynak veride böyle ve bazı
    # değerler "teyit bekliyor" notu taşıyor). "Şu an açık mı?" sorgusu için
    # yapılandırılmış RestaurantOpeningHour modeli ayrıca planlandı.
    opening_hours = models.TextField(
        blank=True,
        null=True,
        verbose_name="Çalışma saatleri (serbest metin)"
    )

    delivery_hours = models.TextField(
        blank=True,
        null=True,
        verbose_name="Paket servis saatleri (serbest metin)"
    )

    cover_image = models.ImageField(
        upload_to="restaurants/",
        blank=True,
        null=True,
        verbose_name="Kapak fotoğrafı"
    )

    has_delivery = models.BooleanField(
        default=False,
        verbose_name="Paket servis var mı?"
    )

    average_rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0,
        verbose_name="Ortalama puan"
    )

    total_reviews = models.PositiveIntegerField(
        default=0,
        verbose_name="Toplam yorum sayısı"
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="Aktif mi?"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Oluşturulma tarihi"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Güncellenme tarihi"
    )

    class Meta:
        verbose_name = "Restoran"
        verbose_name_plural = "Restoranlar"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.name

