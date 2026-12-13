from datetime import date, datetime, time
from decimal import Decimal

from django.db.models.fields.files import FieldFile

from .models import AuditLog


def to_json(value):
    """Model değerini JSON'a yazılabilir hale getirir (eski/yeni değer kaydı)."""
    if isinstance(value, FieldFile):
        return value.name or None
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, time):
        return value.strftime("%H:%M")
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def snapshot(instance, fields):
    """{"alan": değer} — alan adları modelin attname'i (product_id gibi)."""
    return {name: to_json(getattr(instance, name)) for name in fields}


def diff(before, after):
    """İki snapshot arasındaki farklar: {"alan": {"old": .., "new": ..}}."""
    return {
        name: {"old": before.get(name), "new": after.get(name)}
        for name in after
        if before.get(name) != after.get(name)
    }


def log_admin_action(admin, action, target=None, *, target_type=None, target_id="",
                     target_repr="", changes=None, note=""):
    """Yönetici işlemini kaydeder (madde 14)."""
    if target is not None:
        target_type = target_type or target._meta.verbose_name
        target_id = str(target.pk) if target.pk is not None else target_id
        target_repr = target_repr or str(target)[:255]

    return AuditLog.objects.create(
        admin=admin if admin is not None and admin.pk else None,
        admin_username=getattr(admin, "username", "") or "",
        action=action,
        target_type=str(target_type or ""),
        target_id=str(target_id or ""),
        target_repr=str(target_repr or "")[:255],
        changes=changes or {},
        note=note,
    )
