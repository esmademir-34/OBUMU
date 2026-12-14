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

    def is_open_at(self, when):
        """Yapılandırılmış saatlere göre açık mı? Saat girilmemişse None.

        Liste görünümlerinde `hours` prefetch edilir; tek tek sorgu atılmaz.
        """
        from .hours import is_open_at

        return is_open_at(
            ((h.weekday, h.opens, h.closes) for h in self.hours.all()), when
        )


class OpeningHour(models.Model):
    """Bir günün çalışma aralığı. Aynı güne birden çok aralık girilebilir
    (öğle arası gibi). Kapanış açılıştan önceyse gece yarısını geçer;
    açılış = kapanış ise 24 saat açıktır. Kaydı olmayan gün kapalıdır."""

    WEEKDAY_CHOICES = [
        (0, "Pazartesi"), (1, "Salı"), (2, "Çarşamba"), (3, "Perşembe"),
        (4, "Cuma"), (5, "Cumartesi"), (6, "Pazar"),
    ]

    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name="hours",
        verbose_name="Restoran",
    )
    weekday = models.PositiveSmallIntegerField(
        choices=WEEKDAY_CHOICES, verbose_name="Gün"
    )
    opens = models.TimeField(verbose_name="Açılış")
    closes = models.TimeField(verbose_name="Kapanış")

    class Meta:
        verbose_name = "Çalışma saati"
        verbose_name_plural = "Çalışma saatleri"
        ordering = ["weekday", "opens"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(weekday__gte=0, weekday__lte=6),
                name="openinghour_weekday_0_6",
            ),
        ]

    def __str__(self):
        return (
            f"{self.restaurant} {self.get_weekday_display()} "
            f"{self.opens:%H:%M}-{self.closes:%H:%M}"
        )



MAX_GALLERY_PHOTOS = 20


class RestaurantPhoto(models.Model):
    """Restoran galerisi (iç mekân, dış görünüş, yemekler...). Kapak fotoğrafı ayrıdır."""

    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name="photos",
        verbose_name="Restoran",
    )
    image = models.ImageField(upload_to="restaurant_gallery/", verbose_name="Fotoğraf")
    caption = models.CharField(max_length=120, blank=True, verbose_name="Açıklama")
    order = models.PositiveSmallIntegerField(
        default=0, verbose_name="Sıra", help_text="Küçük sayı önce gösterilir."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Galeri fotoğrafı"
        verbose_name_plural = "Galeri fotoğrafları"
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.restaurant} – fotoğraf #{self.pk}"
