"""İşletme başvurusu, işletme hesabı ve değişiklik bildirimleri
(OBUMU kararları, madde 8 ve 9).

Akış:
1. İşletme sahibi normal üye olarak kayıt olur, giriş yapar ve başvuru gönderir.
2. Başvuru yönetici paneline düşer; yönetici işletmeyi telefonla doğrular.
3. Yönetici onaylayınca başvuru bir restorana bağlanır (mevcut ya da yeni) ve
   başvuran kullanıcı o restoranın işletme hesabı olur (RestaurantManager).
4. İşletme yalnızca kendi restoranını yönetir. Değişiklikleri hemen yayınlanır,
   her değişiklik yöneticilere bildirim (ChangeRecord) olarak düşer; yönetici
   gerekirse geri alır.
"""
from django.conf import settings
from django.db import models

from restaurants.models import Restaurant


class BusinessApplication(models.Model):
    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Bekliyor"),
        (STATUS_APPROVED, "Onaylandı"),
        (STATUS_REJECTED, "Reddedildi"),
    ]

    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="business_applications",
        verbose_name="Başvuran hesap",
    )
    restaurant_name = models.CharField(max_length=150, verbose_name="Restoran adı")
    contact_first_name = models.CharField(max_length=150, verbose_name="Yetkili adı")
    contact_last_name = models.CharField(max_length=150, verbose_name="Yetkili soyadı")
    phone = models.CharField(max_length=20, verbose_name="Telefon")
    email = models.EmailField(verbose_name="E-posta")
    address = models.TextField(verbose_name="Açık adres")
    description = models.TextField(blank=True, verbose_name="Kısa açıklama")

    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING,
        db_index=True, verbose_name="Durum",
    )
    phone_verified = models.BooleanField(
        default=False,
        verbose_name="Telefonla doğrulandı",
        help_text="Yönetici işletmeyi arayıp doğruladıktan sonra işaretler. "
                  "İşaretlenmeden onaylanamaz.",
    )
    # Onaylarken bağlanacak restoran: boş bırakılırsa başvurudaki bilgilerle yeni açılır.
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applications",
        verbose_name="Bağlanan restoran",
    )
    admin_note = models.TextField(blank=True, verbose_name="Yönetici notu")
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="İnceleyen",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name="İncelenme")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Başvuru tarihi")

    class Meta:
        verbose_name = "İşletme başvurusu"
        verbose_name_plural = "İşletme başvuruları"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.restaurant_name} ({self.get_status_display()})"


class RestaurantManager(models.Model):
    """Bir kullanıcının bir restoranı yönetme yetkisi (işletme hesabı)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="managed_restaurants",
        verbose_name="Kullanıcı",
    )
    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name="managers",
        verbose_name="Restoran",
    )
    is_active = models.BooleanField(default=True, verbose_name="Aktif mi?")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "İşletme hesabı"
        verbose_name_plural = "İşletme hesapları"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "restaurant"], name="manager_unique_user_restaurant"
            ),
        ]

    def __str__(self):
        return f"{self.user} → {self.restaurant}"


class ChangeRecord(models.Model):
    """İşletmenin yaptığı bir değişiklik = yöneticilere sistem içi bildirim."""

    TARGET_RESTAURANT = "restaurant"
    TARGET_MENU_ITEM = "menu_item"
    TARGET_HOURS = "opening_hours"
    TARGET_PHOTO = "photo"
    TARGET_CHOICES = [
        (TARGET_RESTAURANT, "Restoran bilgisi"),
        (TARGET_MENU_ITEM, "Menü ürünü"),
        (TARGET_HOURS, "Çalışma saatleri"),
        (TARGET_PHOTO, "Galeri fotoğrafı"),
    ]
    ACTION_CHOICES = [
        ("create", "Ekleme"),
        ("update", "Değiştirme"),
        ("delete", "Silme"),
    ]

    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name="change_records",
        verbose_name="İşletme",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="+",
        verbose_name="İşlemi yapan hesap",
    )
    actor_username = models.CharField(max_length=150, verbose_name="Hesap adı")
    target_type = models.CharField(
        max_length=20, choices=TARGET_CHOICES, verbose_name="Ne değişti"
    )
    target_id = models.PositiveIntegerField(null=True, blank=True, verbose_name="Kayıt no")
    action = models.CharField(max_length=10, choices=ACTION_CHOICES, verbose_name="İşlem")
    # {"alan": {"old": eski, "new": yeni}}; silmede eski kaydın tamamı "old"da.
    changes = models.JSONField(default=dict, verbose_name="Eski / yeni değerler")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="Tarih")

    is_read = models.BooleanField(default=False, db_index=True, verbose_name="Okundu")
    reverted_at = models.DateTimeField(null=True, blank=True, verbose_name="Geri alındı")
    reverted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        verbose_name="Geri alan",
    )

    class Meta:
        verbose_name = "İşletme değişikliği (bildirim)"
        verbose_name_plural = "İşletme değişiklikleri (bildirimler)"
        ordering = ["-created_at", "-id"]

    def summary(self):
        fields = ", ".join(self.changes) if self.action == "update" else ""
        return (
            f"{self.get_action_display()}: {self.get_target_type_display()}"
            + (f" #{self.target_id}" if self.target_id else "")
            + (f" ({fields})" if fields else "")
        )

    def __str__(self):
        return f"{self.restaurant} – {self.summary()}"
