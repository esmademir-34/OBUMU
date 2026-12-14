"""Çalışma saatleri: serbest metni ayrıştırma ve "şu an açık mı?" hesabı.

Kurallar:
- Gün: 0 = Pazartesi … 6 = Pazar.
- Kapanış açılıştan önceyse (ör. 17:00 - 04:00) gece yarısını geçer; ertesi
  gün sabah 04:00'e kadar açık sayılır.
- Açılış = kapanış (ör. 00:00 - 00:00) tam 24 saat demektir.
- Bir gün için kayıt yoksa o gün kapalıdır. Restoranın hiç kaydı yoksa
  durum BİLİNMİYOR (None) — tahmin yürütülmez.
"""
import re
from datetime import time, timedelta

WEEKDAY_NAMES = (
    "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar",
)
ALL_DAYS = tuple(range(7))
WEEKDAYS = tuple(range(5))
SATURDAY, SUNDAY = 5, 6

_TIME = r"(\d{1,2})[:.](\d{2})"
_RANGE = re.compile(rf"^{_TIME}\s*-\s*{_TIME}$")


def _parse_time(hour, minute):
    hour, minute = int(hour), int(minute)
    if hour == 24 and minute == 0:
        return time(0, 0)
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"Geçersiz saat: {hour}:{minute:02d}")
    return time(hour, minute)


def _parse_range(text):
    match = _RANGE.match(text.strip())
    if not match:
        return None
    h1, m1, h2, m2 = match.groups()
    try:
        return _parse_time(h1, m1), _parse_time(h2, m2)
    except ValueError:  # "25:00" gibi geçersiz saat: tahmin yürütülmez
        return None


def parse_opening_hours(text):
    """Serbest metni [(gün, açılış, kapanış), ...] listesine çevirir.

    Anlamı kesin olmayan metinlerde (mevsimlik "Yaz/Kış", "teyit bekliyor",
    tanınmayan biçimler) None döner; bunlar yöneticinin elle girmesi için
    raporlanır, uydurulmaz.
    """
    if not text:
        return None

    value = " ".join(text.split())
    lowered = value.lower()

    # Mevsimlik saatler: hangi ayların "yaz" sayılacağı belli değil, uydurulmaz.
    if "teyit" in lowered or "yaz:" in lowered or "kış:" in lowered:
        return None

    # "Her gün 09:00 - 00:00" / "Her gün: 09:00 - 00:00" → baştaki ifade atılır.
    every_day = re.match(r"^her ?g[üu]n:?\s*(.*)$", lowered)
    if every_day:
        value = lowered = every_day.group(1)

    if lowered in ("7/24 açık", "7/24 acik", "7/24", "24 saat açık", "24 saat acik"):
        return [(day, time(0, 0), time(0, 0)) for day in ALL_DAYS]

    # "08:00 - 20:00 (Pazar günü kapalı)" / "(Pazar günleri kapalı)"
    sunday_closed = re.match(
        r"^(.*?)\s*\(pazar günü kapalı\)$|^(.*?)\s*\(pazar günleri kapalı\)$", lowered
    )
    if sunday_closed:
        rng = _parse_range(sunday_closed.group(1) or sunday_closed.group(2))
        if rng is None:
            return None
        return [(day, *rng) for day in range(6)]

    # "Hafta içi: 07:00 - 20:30 / Cumartesi: 07:00 - 17:00 / Pazar: Kapalı"
    if lowered.startswith("hafta içi"):
        rows = []
        for part in value.split("/"):
            if ":" not in part:
                return None
            label, _, hours = part.partition(":")
            label = label.strip().lower()
            days = {
                "hafta içi": WEEKDAYS,
                "cumartesi": (SATURDAY,),
                "pazar": (SUNDAY,),
                "hafta sonu": (SATURDAY, SUNDAY),
            }.get(label)
            if days is None:
                return None
            if hours.strip().lower() == "kapalı":
                continue
            rng = _parse_range(hours)
            if rng is None:
                return None
            rows += [(day, *rng) for day in days]
        return rows

    rng = _parse_range(value)
    if rng is not None:
        return [(day, *rng) for day in ALL_DAYS]

    return None


def _covers(opens, closes, moment, *, from_previous_day):
    """Bir kayıt (opens, closes) verilen saati kapsıyor mu?"""
    overnight = closes <= opens  # 24 saat de buraya girer (opens == closes)

    if from_previous_day:
        # Dünkü gece yarısını geçen kayıt bugün `closes`'a kadar sürer.
        return overnight and opens != closes and moment < closes

    if not overnight:
        return opens <= moment < closes
    return moment >= opens


def is_open_at(rows, when):
    """rows: (gün, açılış, kapanış) listesi; when: yerel saatli datetime.

    Kayıt yoksa None (bilinmiyor).
    """
    rows = list(rows)
    if not rows:
        return None

    today = when.weekday()
    yesterday = (when - timedelta(days=1)).weekday()
    moment = when.time()

    for day, opens, closes in rows:
        if day == today and _covers(opens, closes, moment, from_previous_day=False):
            return True
        if day == yesterday and _covers(opens, closes, moment, from_previous_day=True):
            return True

    return False
