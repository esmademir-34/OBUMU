"""İşletme değişikliklerini kaydetme (bildirim) ve yöneticinin geri alması.

Geri alma güvenlidir: kayıt değişiklikten sonra yeniden değiştiyse (şu anki
değer, bildirimdeki "yeni" değer değilse) geri alma yapılmaz; yönetici önce
daha yeni değişikliği geri almalıdır. Böylece başkasının sonraki düzeltmesi
sessizce ezilmez.
"""
from datetime import time

from django.db import transaction
from django.utils import timezone

from audit.utils import diff, log_admin_action, snapshot
from products.models import MenuItem
from restaurants.models import OpeningHour, Restaurant, RestaurantPhoto

from .models import ChangeRecord

# İşletmenin değiştirebildiği alanlar (puan, aktiflik vb. değiştiremez).
RESTAURANT_FIELDS = (
    "name", "description", "phone", "package_phone", "address",
    "latitude", "longitude", "has_delivery", "delivery_hours", "cover_image",
)
MENU_ITEM_FIELDS = (
    "product_id", "name", "description", "price", "grams", "image", "is_available",
)
PHOTO_FIELDS = ("image", "caption", "order")

# Tek tek kayıtlardan oluşan değişiklik türleri: (model, kullanıcıya gösterilen ad).
ROW_TARGETS = {
    ChangeRecord.TARGET_MENU_ITEM: (MenuItem, "menü ürünü"),
    ChangeRecord.TARGET_PHOTO: (RestaurantPhoto, "galeri fotoğrafı"),
}


class RevertError(Exception):
    pass


def hours_snapshot(restaurant):
    return [
        [h.weekday, h.opens.strftime("%H:%M"), h.closes.strftime("%H:%M")]
        for h in restaurant.hours.order_by("weekday", "opens", "closes")
    ]


def record(restaurant, actor, target_type, action, changes, target_id=None):
    """Değişikliği kaydeder; değişen bir şey yoksa kayıt açmaz."""
    if not changes:
        return None
    return ChangeRecord.objects.create(
        restaurant=restaurant,
        actor=actor,
        actor_username=actor.username,
        target_type=target_type,
        target_id=target_id,
        action=action,
        changes=changes,
    )


def _set_fields(instance, values):
    for name, value in values.items():
        field = instance._meta.get_field(name.removesuffix("_id"))
        if name.endswith("_id"):
            setattr(instance, name, value)
        elif field.get_internal_type() in ("FileField", "ImageField"):
            setattr(instance, name, value or None)
        else:
            setattr(instance, name, field.to_python(value))


def _check_current(current, change_record):
    for name, values in change_record.changes.items():
        if current.get(name) != values["new"]:
            raise RevertError(
                f"'{name}' alanı bu değişiklikten sonra yeniden değişmiş "
                f"(şu an: {current.get(name)!r}). Önce daha yeni değişikliği geri alın."
            )


@transaction.atomic
def revert(change_record, admin):
    """Bildirimdeki değişikliği geri alır ve yönetici işlem kaydına yazar."""
    if change_record.reverted_at:
        raise RevertError("Bu değişiklik zaten geri alınmış.")

    target, action = change_record.target_type, change_record.action
    changes = change_record.changes

    if target == ChangeRecord.TARGET_RESTAURANT:
        restaurant = Restaurant.objects.select_for_update().get(
            pk=change_record.restaurant_id
        )
        _check_current(snapshot(restaurant, changes), change_record)
        _set_fields(restaurant, {k: v["old"] for k, v in changes.items()})
        restaurant.save()

    elif target == ChangeRecord.TARGET_HOURS:
        restaurant = change_record.restaurant
        if hours_snapshot(restaurant) != changes["hours"]["new"]:
            raise RevertError(
                "Çalışma saatleri bu değişiklikten sonra yeniden değişmiş. "
                "Önce daha yeni değişikliği geri alın."
            )
        restaurant.hours.all().delete()
        OpeningHour.objects.bulk_create(
            OpeningHour(
                restaurant=restaurant,
                weekday=day,
                opens=time.fromisoformat(opens),
                closes=time.fromisoformat(closes),
            )
            for day, opens, closes in changes["hours"]["old"]
        )

    elif target in ROW_TARGETS:
        model, label = ROW_TARGETS[target]
        item = model.objects.filter(pk=change_record.target_id).first()

        if action == "create":
            if item is not None:
                item.delete()
        elif action == "delete":
            if item is not None:
                raise RevertError(f"Bu numarayla bir {label} zaten var.")
            item = model(
                pk=change_record.target_id, restaurant=change_record.restaurant
            )
            _set_fields(item, {k: v["old"] for k, v in changes.items()})
            item.save()
        else:
            if item is None:
                raise RevertError(
                    f"{label.capitalize()} sonradan silinmiş; önce silmeyi geri alın.")
            _check_current(snapshot(item, changes), change_record)
            _set_fields(item, {k: v["old"] for k, v in changes.items()})
            item.save()
    else:  # pragma: no cover - bilinmeyen tür
        raise RevertError("Bilinmeyen değişiklik türü.")

    change_record.reverted_at = timezone.now()
    change_record.reverted_by = admin
    change_record.is_read = True
    change_record.save(update_fields=["reverted_at", "reverted_by", "is_read"])

    log_admin_action(
        admin, "revert", change_record,
        target_repr=f"{change_record.restaurant}: {change_record.summary()}",
        changes={k: {"old": v["new"], "new": v["old"]} for k, v in changes.items()},
    )


__all__ = [
    "RESTAURANT_FIELDS", "MENU_ITEM_FIELDS", "PHOTO_FIELDS", "RevertError",
    "diff", "hours_snapshot", "record", "revert", "snapshot",
]
