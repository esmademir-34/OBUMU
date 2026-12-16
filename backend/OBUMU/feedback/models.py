"""Sitedeki "Sorun bildir" formundan gelen geri bildirimler."""
from django.conf import settings
from django.db import models


class Feedback(models.Model):
    CATEGORY_BUG = "bug"
    CATEGORY_SUGGESTION = "suggestion"
    CATEGORY_COMPLAINT = "complaint"
    CATEGORY_OTHER = "other"
    CATEGORY_CHOICES = [
        (CATEGORY_BUG, "Hata"),
        (CATEGORY_SUGGESTION, "Öneri"),
        (CATEGORY_COMPLAINT, "Şikâyet"),
        (CATEGORY_OTHER, "Diğer"),
    ]

    STATUS_NEW = "new"
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_RESOLVED = "resolved"
    STATUS_CHOICES = [
        (STATUS_NEW, "Yeni"),
        (STATUS_IN_PROGRESS, "İnceleniyor"),
        (STATUS_RESOLVED, "Çözüldü"),
    ]

    MESSAGE_MIN = 10
    MESSAGE_MAX = 2000

    category = models.CharField("Kategori", max_length=20, choices=CATEGORY_CHOICES)
    message = models.TextField("Mesaj", max_length=MESSAGE_MAX)
    email = models.EmailField("E-posta", blank=True)
    page_url = models.CharField("Sayfa adresi", max_length=500, blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="Kullanıcı", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="feedbacks",
    )
    status = models.CharField(
        "Durum", max_length=20, choices=STATUS_CHOICES, default=STATUS_NEW
    )
    admin_note = models.TextField("Yönetici notu", blank=True)
    created_at = models.DateTimeField("Tarih", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Sorun bildirimi"
        verbose_name_plural = "Sorun bildirimleri"

    def __str__(self):
        return f"{self.get_category_display()} — {self.message[:40]}"
