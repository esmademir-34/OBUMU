"""KVKK: hesap silinince kişisel bilgileri işlem kayıtlarından siler.

Kaydın kendisi (hangi alan, ne zaman, hangi yönetici) kalır; kullanıcı adı ve
ad, e-posta, telefon, yorum metni gibi eski/yeni değerler silinir. İşlemi yapan YÖNETİCİNİN adı (AuditLog.admin_username) bilerek
korunur: yoksa bir yönetici hesabını sildirip izini kaybettirebilirdi.
"""
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import pre_delete
from django.dispatch import receiver

from .models import AuditLog

DELETED_USERNAME = "Silinmiş kullanıcı"
DELETED_VALUE = "Silindi"

# Kayıt adları kullanıcı adıyla başlayan modellerin __str__ ayraçları:
# yorum ve işletme hesabı (→), favori (♥), metin onayı (—).
SEPARATORS = (" → ", " ♥ ", " — ")


def _scrub_text(text, username):
    for separator in SEPARATORS:
        prefix = f"{username}{separator}"
        if text.startswith(prefix):
            return f"{DELETED_USERNAME}{separator}{text[len(prefix):]}"
    return text


def _scrub_changes(changes, fields):
    """Kişisel alanların eski/yeni değerlerini siler; alanın değiştiği bilgisi kalır.

    Biçimler: {"email": {"old", "new"}} ve silinen kayıtta {"deleted": {"email": ...}}.
    """
    def clean(name, value):
        if not value:
            return value
        return DELETED_USERNAME if name in ("username", "manager") else DELETED_VALUE

    result = {}
    for name, value in changes.items():
        if name == "deleted" and isinstance(value, dict):
            value = {k: clean(k, v) if k in fields else v for k, v in value.items()}
        elif name in fields and isinstance(value, dict):
            value = {k: clean(name, v) for k, v in value.items()}
        result[name] = value
    return result


def _logs_about(model, owner_field, user):
    """Kullanıcının bu modeldeki (silinmişler dahil) kayıtları hakkındaki işlem kayıtları."""
    logs = AuditLog.objects.filter(target_type=str(model._meta.verbose_name))
    ids = {str(pk) for pk in
           model.objects.filter(**{owner_field: user}).values_list("pk", flat=True)}
    ids.update(logs.filter(**{f"changes__deleted__{owner_field}_id": user.pk})
               .values_list("target_id", flat=True))
    return logs.filter(target_id__in=ids)


def _forget_personal_values(user):
    from business.models import BusinessApplication
    from feedback.models import Feedback
    from reviews.models import Review

    user_logs = AuditLog.objects.filter(
        target_type=str(User._meta.verbose_name), target_id=str(user.pk))
    user_logs.update(target_repr=DELETED_USERNAME)

    applications = _logs_about(BusinessApplication, "applicant", user)
    applications.update(note="")  # ret notu serbest metindir, kişisel bilgi içerebilir

    review_type = str(Review._meta.verbose_name)
    for logs, fields in (
        (user_logs, {"username", "email", "first_name", "last_name"}),
        (applications, {"contact_first_name", "contact_last_name", "phone", "email",
                        "address", "description", "admin_note", "manager"}),
        (_logs_about(Feedback, "user", user), {"email"}),
        (_logs_about(Review, "user", user), {"comment"}),
        # Kullanıcının daha önce kendi sildiği yorumlar yalnızca adından bulunur.
        (AuditLog.objects.filter(target_type=review_type,
                                 target_repr__startswith=f"{user.username} → "),
         {"comment"}),
    ):
        for log in logs:
            log.changes = _scrub_changes(log.changes, fields)
            log.save(update_fields=["changes"])


def forget_username(user):
    from business.models import ChangeRecord

    username = user.username
    ChangeRecord.objects.filter(actor=user).update(actor_username=DELETED_USERNAME)

    _forget_personal_values(user)  # adlar silinmeden önce: kayıtlar addan da bulunur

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
    from feedback.models import Feedback

    # Bildirim kalır ama e-postası silinir (hesabı yönetici silse de).
    Feedback.objects.filter(user=instance).update(email="")
    forget_username(instance)
