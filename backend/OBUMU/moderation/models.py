"""Yorum şikâyeti ve moderasyon (OBUMU kararları, madde 6).

- Yorum yazılırken / düzenlenirken yasaklı kelimeler ve spam kontrol edilir
  (checks.py); uygunsuz yorum kaydedilmez.
- Kullanıcılar yorumu bir sebeple şikâyet eder; şikâyet yönetici paneline düşer.
- Yönetici yorumu bırakır ya da kaldırır (yorum silinmez, gizlenir).
- Kullanıcıya yorum yasağı veya hesap cezası uygulanmaz.
"""
from django.conf import settings
from django.db import models

from reviews.models import Review


class BannedWord(models.Model):
    word = models.CharField(
        max_length=100, unique=True, verbose_name="Kelime / ifade",
        help_text="Kelimenin başı eşleşir: 'xyz' yazarsanız 'xyzler' de yakalanır. "
                  "Büyük/küçük harf ve Türkçe karakter fark etmez.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Yasaklı kelime"
        verbose_name_plural = "Yasaklı kelimeler"
        ordering = ["word"]

    def __str__(self):
        return self.word


class ReviewReport(models.Model):
    REASON_CHOICES = [
        ("insult", "Hakaret veya küfür"),
        ("threat", "Tehdit"),
        ("spam", "Reklam veya spam"),
        ("misleading", "Yanlış veya yanıltıcı bilgi"),
        ("personal_info", "Kişisel bilgi paylaşımı"),
        ("other", "Diğer"),
    ]
    STATUS_PENDING = "pending"
    STATUS_KEPT = "kept"
    STATUS_REMOVED = "removed"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Bekliyor"),
        (STATUS_KEPT, "Yorum bırakıldı"),
        (STATUS_REMOVED, "Yorum kaldırıldı"),
    ]

    review = models.ForeignKey(
        Review, on_delete=models.CASCADE, related_name="reports", verbose_name="Yorum"
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name="review_reports", verbose_name="Şikâyet eden",
    )
    reason = models.CharField(max_length=20, choices=REASON_CHOICES, verbose_name="Sebep")
    note = models.TextField(max_length=500, blank=True, verbose_name="Açıklama")
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING,
        db_index=True, verbose_name="Durum",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+", verbose_name="İnceleyen",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True, verbose_name="İncelenme")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Tarih")

    class Meta:
        verbose_name = "Yorum şikâyeti"
        verbose_name_plural = "Yorum şikâyetleri"
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["review", "reporter"], name="report_once_per_user"
            ),
        ]

    def __str__(self):
        return f"Yorum #{self.review_id}: {self.get_reason_display()}"
