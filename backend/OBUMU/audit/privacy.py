"""KVKK: hesap silinince kullanıcı adını işlem kayıtlarından siler.

Kaydın kendisi (ne, ne zaman, eski/yeni değer) kalır; yalnızca kimin olduğu
silinir. İşlemi yapan YÖNETİCİNİN adı (AuditLog.admin_username) bilerek
korunur: yoksa bir yönetici hesabını sildirip izini kaybettirebilirdi.
"""
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import pre_delete
from django.dispatch import receiver

from .models import AuditLog

DELETED_USERNAME = "Silinmiş kullanıcı"

# Kayıt adları kullanıcı adıyla başlayan modellerin __str__ ayraçları:
# yorum ve işletme hesabı (→), favori (♥), metin onayı (—).
SEPARATORS = (" → ", " ♥ ", " — ")


def _scrub_text(text, username):
    for separator in SEPARATORS:
        prefix = f"{username}{separator}"
        if text.startswith(prefix):
            return f"{DELETED_USERNAME}{separator}{text[len(prefix):]}"
    return text


def _scrub_username_values(changes):
    """Kullanıcı kaydının {"username": {"old", "new"}} / {"deleted": {...}} değerleri."""
    changes = dict(changes)
    if "username" in changes:
        changes["username"] = {
            key: DELETED_USERNAME if value else value
            for key, value in changes["username"].items()
        }
    if isinstance(changes.get("deleted"), dict) and "username" in changes["deleted"]:
        changes["deleted"] = {**changes["deleted"], "username": DELETED_USERNAME}
    return changes


def forget_username(user):
    from business.models import ChangeRecord

    username = user.username
    ChangeRecord.objects.filter(actor=user).update(actor_username=DELETED_USERNAME)

    # Hesabın kendisi üzerinde yapılmış yönetici işlemleri.
    for log in AuditLog.objects.filter(
        target_type=str(User._meta.verbose_name), target_id=str(user.pk)
    ):
        log.target_repr = DELETED_USERNAME
        log.changes = _scrub_username_values(log.changes)
        log.save(update_fields=["target_repr", "changes"])

    # Yorumu, favorisi, işletme yetkisi gibi kayıtlar ("ayse → Lokanta").
    for field in ("target_repr", "note"):
        for log in AuditLog.objects.filter(**{f"{field}__startswith": f"{username} "}):
            text = _scrub_text(getattr(log, field), username)
            setattr(log, field, text[:255] if field == "target_repr" else text)
            log.save(update_fields=[field])

    # Django'nun kendi "son işlemler" listesi.
    LogEntry.objects.filter(
        content_type=ContentType.objects.get_for_model(User), object_id=str(user.pk)
    ).update(object_repr=DELETED_USERNAME)
    for entry in LogEntry.objects.filter(object_repr__startswith=f"{username} "):
        entry.object_repr = _scrub_text(entry.object_repr, username)[:200]
        entry.save(update_fields=["object_repr"])


@receiver(pre_delete, sender=User)
def forget_username_on_delete(sender, instance, **kwargs):
    forget_username(instance)
