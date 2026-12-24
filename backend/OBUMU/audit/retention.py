"""KVKK: işlem kayıtları en fazla 2 yıl saklanır (ekip kararı, 25.12.2026).

Ücretsiz sunucuda zamanlanmış iş olmadığı için süresi dolan kayıtlar, yeni bir
işlem kaydı yazıldığında silinir. Ziyaret/tıklama istatistikleri ve
doğrulanmamış hesaplar bilerek silinmez (süresiz saklanır).
"""
from datetime import timedelta

from django.contrib.admin.models import LogEntry
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from business.models import ChangeRecord

from .models import AuditLog

RETENTION = timedelta(days=2 * 365)


def delete_expired_records():
    limit = timezone.now() - RETENTION
    AuditLog.objects.filter(created_at__lt=limit).delete()
    ChangeRecord.objects.filter(created_at__lt=limit).delete()
    LogEntry.objects.filter(action_time__lt=limit).delete()  # Django'nun "son işlemler"i


@receiver(post_save, sender=AuditLog)
@receiver(post_save, sender=ChangeRecord)
def delete_expired_on_new_record(sender, created, **kwargs):
    if created:
        delete_expired_records()
