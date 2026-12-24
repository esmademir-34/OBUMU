"""Yönetici işlem kaydı (OBUMU kararları, madde 14).

Yöneticinin her işlemi kaydedilir: kim, ne zaman, ne yaptı, hangi kayıt,
varsa eski/yeni değerler. Kayıtlar yönetici panelinde salt okunurdur;
düzenlenemez ve silinemez.
"""
from django.conf import settings
from django.db import models


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ("create", "Oluşturma"),
        ("update", "Güncelleme"),
        ("delete", "Silme"),
        ("approve", "Onaylama"),
        ("reject", "Reddetme"),
        ("revert", "Geri alma"),
        ("other", "Diğer"),
    ]

    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="+",
        verbose_name="Yönetici",
    )
    # Yöneticinin hesabı silinse de kimin yaptığı okunabilsin (bkz. privacy.py).
    admin_username = models.CharField(max_length=150, verbose_name="Yönetici adı")
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, verbose_name="İşlem")
    target_type = models.CharField(max_length=100, verbose_name="Kayıt türü")
    target_id = models.CharField(max_length=64, blank=True, verbose_name="Kayıt no")
    target_repr = models.CharField(max_length=255, blank=True, verbose_name="Kayıt")
    # {"alan": {"old": ..., "new": ...}} ya da silinen kaydın son hali.
    changes = models.JSONField(default=dict, blank=True, verbose_name="Değişiklikler")
    note = models.TextField(blank=True, verbose_name="Not")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name="Tarih")

    class Meta:
        verbose_name = "Yönetici işlem kaydı"
        verbose_name_plural = "Yönetici işlem kayıtları"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.admin_username}: {self.get_action_display()} {self.target_repr}"
