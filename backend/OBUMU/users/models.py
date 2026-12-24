from django.conf import settings
from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    phone = models.CharField(max_length=15, unique=True)

    profile_photo = models.ImageField(
        upload_to='profile_photos/',
        blank=True,
        null=True
    )

    # Hesap bir kez etkinleşince True olur (signals.py) ve öyle kalır. Etkin
    # değilken True ise hesabı yönetici kapatmıştır: doğrulama e-postası veya
    # eski bağlantı hesabı yeniden açamaz, yalnızca yönetici açar.
    was_activated = models.BooleanField(
        default=False, db_default=False, editable=False,
        verbose_name='Daha önce etkinleşti',
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.username


def is_closed(user):
    """Hesap yönetici tarafından kapatılmış mı? (Doğrulanmamış hesap kapalı sayılmaz.)"""
    return not user.is_active and UserProfile.objects.filter(
        user=user, was_activated=True).exists()


class LegalConsent(models.Model):
    """KVKK: kullanıcının Aydınlatma Metni ve Kullanım Koşulları'nın hangi
    sürümünü ne zaman onayladığı."""

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='legal_consents',
        verbose_name='Kullanıcı',
    )
    version = models.CharField(max_length=20, verbose_name='Metin sürümü')
    accepted_at = models.DateTimeField(auto_now_add=True, verbose_name='Onay tarihi')

    class Meta:
        verbose_name = 'Metin onayı'
        verbose_name_plural = 'Metin onayları'
        ordering = ['-accepted_at', '-id']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'version'], name='consent_once_per_version'
            ),
        ]

    def __str__(self):
        return f'{self.user.username} — sürüm {self.version}'


def terms_status(user):
    """Profilde gösterilen onay durumu."""
    current = settings.LEGAL_TERMS_VERSION or None
    accepted = (
        user.legal_consents.values_list('version', flat=True).first()
    )
    return {
        'current_version': current,
        'accepted_version': accepted,
        'needs_acceptance': bool(current) and not user.legal_consents.filter(
            version=current).exists(),
    }
