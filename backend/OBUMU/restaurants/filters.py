"""Restoran listesi için sorgu parametresi ayrıştırma, arama ve konum mantığı.

Geçersiz parametreler sessizce yok sayılmaz; 400 yanıtı üretilir, böylece
frontend hataları erken fark eder.
"""
import hashlib
import math
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from django.db.models import F
from django.utils import timezone
from rest_framework.exceptions import ValidationError

EARTH_RADIUS_KM = 6371.0088

# Bir enlem derecesi ~111 km'dir; sınır kutusu için bilerek biraz cömert
# (küçük) değer kullanılır, kesin eleme Haversine ile yapılır.
KM_PER_DEGREE_LATITUDE = 110.0

# İstemcinin `ordering` olarak gönderebileceği değerler (başında "-" ile ters).
ORDERING_FIELDS = {
    'name': 'name',
    'average_rating': 'average_rating',
    'total_reviews': 'total_reviews',
    'created_at': 'created_at',
    # Menüden otomatik hesaplanır; menüsü olmayanlar her iki yönde de sona.
    'average_price': 'average_price',
}
DISTANCE_ORDERING = 'distance'
# Popüler: en çok yorumlanan, sonra en çok favorilenen, sonra en çok tıklanan.
POPULAR_ORDERING = 'popular'
POPULAR_KEYS = ('total_reviews', 'favorites_count', 'click_count')


def daily_mixed_order(restaurants, day):
    """Filtre/sıralama seçilmediğinde: her gün farklı, gün içinde sabit karışık
    sıra (madde 3). Sabit olması sayfalamada tekrar/atlama olmamasını sağlar."""
    def key(restaurant):
        digest = hashlib.sha256(f"{day.isoformat()}:{restaurant.pk}".encode())
        return digest.hexdigest()

    return sorted(restaurants, key=key)

_TURKISH_FOLD = str.maketrans({
    'İ': 'i', 'I': 'i', 'ı': 'i',
    'Ğ': 'g', 'ğ': 'g',
    'Ü': 'u', 'ü': 'u',
    'Ş': 's', 'ş': 's',
    'Ö': 'o', 'ö': 'o',
    'Ç': 'c', 'ç': 'c',
})


def fold_text(value):
    """Aramayı Türkçe karakter ve büyük/küçük harften bağımsız yapar.

    "Ciğerci", "CİĞERCİ" ve "ciger" aynı biçime indirgenir. SQLite'ın LIKE'ı
    yalnızca ASCII harflerde büyük/küçük harf duyarsızdır; bu nedenle arama
    Python tarafında bu fonksiyonla yapılır.
    """
    if not value:
        return ''

    text = value.translate(_TURKISH_FOLD).lower()
    text = unicodedata.normalize('NFKD', text)

    return ''.join(ch for ch in text if not unicodedata.combining(ch)).strip()


_TR_ALPHABET = "abcçdefgğhıijklmnoöprsştuüvyz"
_TR_RANK = {ch: i for i, ch in enumerate(_TR_ALPHABET)}


def turkish_key(text):
    """Türk alfabesine göre sıralama anahtarı ("Çorba" < "Döner").

    Veritabanı sıralaması sunucu ayarına bağlı (SQLite "Ç"yi "Z"den sonraya
    koyar), bu yüzden küçük listeler Python'da bu anahtarla sıralanır.
    """
    lowered = (text or "").replace("I", "ı").replace("İ", "i").lower()
    return [(_TR_RANK.get(ch, 100 + ord(ch)), ch) for ch in lowered]


def haversine_km(lat1, lon1, lat2, lon2):
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = phi2 - phi1
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )

    return 2 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def _parse_float(params, name, minimum=None, maximum=None):
    raw = params.get(name)

    if raw is None or raw == '':
        return None

    try:
        value = float(raw)
    except (TypeError, ValueError):
        raise ValidationError({name: "Geçerli bir sayı olmalı."})

    if not math.isfinite(value):
        raise ValidationError({name: "Geçerli bir sayı olmalı."})

    if minimum is not None and value < minimum:
        raise ValidationError({name: f"En az {minimum:g} olmalı."})

    if maximum is not None and value > maximum:
        raise ValidationError({name: f"En fazla {maximum:g} olmalı."})

    return value


def _parse_bool(params, name):
    raw = params.get(name)

    if raw is None or raw == '':
        return None

    lowered = raw.strip().lower()

    if lowered in ('true', '1', 'yes', 'evet'):
        return True

    if lowered in ('false', '0', 'no', 'hayir', 'hayır'):
        return False

    raise ValidationError({name: "true veya false olmalı."})


@dataclass
class RestaurantFilters:
    search: str = ''
    district: str = ''
    city: str = ''
    has_delivery: Optional[bool] = None
    min_rating: Optional[float] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    radius_km: Optional[float] = None
    ordering: str = ''
    is_open: Optional[bool] = None
    now: Optional[datetime] = None

    @property
    def has_location(self):
        return self.lat is not None and self.lon is not None

    @classmethod
    def from_query_params(cls, params, require_location=False, now=None):
        lat = _parse_float(params, 'lat', -90, 90)
        lon = _parse_float(params, 'lon', -180, 180)
        radius_km = _parse_float(params, 'radius', minimum=0)

        if (lat is None) != (lon is None):
            raise ValidationError({
                'lat' if lat is None else 'lon':
                    "Konum için lat ve lon birlikte gönderilmeli."
            })

        if require_location and lat is None:
            raise ValidationError({
                'lat': "Bu uç nokta için lat ve lon zorunlu."
            })

        if radius_km is not None and lat is None:
            raise ValidationError({
                'radius': "radius için lat ve lon da gönderilmeli."
            })

        if radius_km is not None and radius_km == 0:
            raise ValidationError({'radius': "0'dan büyük olmalı (km)."})

        ordering = (params.get('ordering') or '').strip()

        if ordering:
            field = ordering.lstrip('-')

            if field == DISTANCE_ORDERING:
                if lat is None:
                    raise ValidationError({
                        'ordering': "distance sıralaması için lat ve lon gerekli."
                    })
                if ordering.startswith('-'):
                    raise ValidationError({
                        'ordering': "distance yalnızca artan sıralanabilir."
                    })
            elif field == POPULAR_ORDERING:
                if ordering.startswith('-'):
                    raise ValidationError({
                        'ordering': "popular yalnızca en popülerden başlar (- olmadan)."
                    })
            elif field not in ORDERING_FIELDS:
                allowed = ', '.join(
                    sorted(ORDERING_FIELDS) + [DISTANCE_ORDERING, POPULAR_ORDERING]
                )
                raise ValidationError({
                    'ordering': f"Geçersiz sıralama. İzin verilenler: {allowed} "
                                f"(başına - koyarak ters çevrilebilir)."
                })

        return cls(
            search=(params.get('search') or '').strip(),
            district=(params.get('district') or '').strip(),
            city=(params.get('city') or '').strip(),
            has_delivery=_parse_bool(params, 'has_delivery'),
            min_rating=_parse_float(params, 'min_rating', 0, 5),
            lat=lat,
            lon=lon,
            radius_km=radius_km,
            ordering=ordering,
            is_open=_parse_bool(params, 'is_open'),
            now=now or timezone.localtime(),
        )

    # ------------------------------------------------------------------
    def apply(self, queryset):
        """QuerySet (konum yoksa) veya `distance_km` eklenmiş liste döndürür."""
        if self.district:
            queryset = queryset.filter(district__iexact=self.district)

        if self.city:
            queryset = queryset.filter(city__iexact=self.city)

        if self.has_delivery is not None:
            queryset = queryset.filter(has_delivery=self.has_delivery)

        if self.min_rating is not None:
            queryset = queryset.filter(average_rating__gte=self.min_rating)

        if self.search:
            queryset = self._apply_search(queryset)

        if self.is_open is not None:
            queryset = self._apply_is_open(queryset)

        if self.has_location:
            return self._apply_location(queryset)

        return self._order_queryset(queryset)

    def _apply_is_open(self, queryset):
        """Çalışma saati girilmemiş restoranlar (durum bilinmiyor) ne "açık"
        ne "kapalı" sonucunda çıkar; tahmin yürütülmez."""
        ids = [
            restaurant.pk
            for restaurant in queryset.prefetch_related('hours')
            if restaurant.is_open_at(self.now) is self.is_open
        ]
        return queryset.filter(pk__in=ids)

    def _apply_search(self, queryset):
        tokens = fold_text(self.search).split()

        if not tokens:
            return queryset

        matching_ids = []

        for pk, name, description, address in queryset.values_list(
            'pk', 'name', 'description', 'address'
        ):
            haystack = fold_text(f"{name}\n{description or ''}\n{address or ''}")

            if all(token in haystack for token in tokens):
                matching_ids.append(pk)

        return queryset.filter(pk__in=matching_ids)

    def _order_queryset(self, queryset):
        if not self.ordering:
            return daily_mixed_order(queryset, self.now.date())

        if self.ordering == POPULAR_ORDERING:
            return queryset.order_by(*(f"-{key}" for key in POPULAR_KEYS), 'id')

        descending = self.ordering.startswith('-')
        column = F(ORDERING_FIELDS[self.ordering.lstrip('-')])
        column = column.desc(nulls_last=True) if descending else column.asc(nulls_last=True)

        return queryset.order_by(column, 'id')

    def _apply_location(self, queryset):
        queryset = queryset.filter(
            latitude__isnull=False,
            longitude__isnull=False
        )

        if self.radius_km is not None:
            # Önce ucuz bir sınır kutusu ile DB'den ele, sonra tam mesafeyi hesapla.
            delta_lat = self.radius_km / KM_PER_DEGREE_LATITUDE
            cos_lat = max(math.cos(math.radians(self.lat)), 0.01)
            delta_lon = self.radius_km / (KM_PER_DEGREE_LATITUDE * cos_lat)

            queryset = queryset.filter(
                latitude__gte=self.lat - delta_lat,
                latitude__lte=self.lat + delta_lat,
                longitude__gte=self.lon - delta_lon,
                longitude__lte=self.lon + delta_lon,
            )

        restaurants = []

        for restaurant in queryset:
            distance = haversine_km(
                self.lat,
                self.lon,
                float(restaurant.latitude),
                float(restaurant.longitude),
            )

            if self.radius_km is not None and distance > self.radius_km:
                continue

            restaurant.distance_km = round(distance, 3)
            restaurants.append(restaurant)

        return self._sort_list(restaurants)

    def _sort_list(self, restaurants):
        ordering = self.ordering or DISTANCE_ORDERING
        descending = ordering.startswith('-')
        field = ordering.lstrip('-')

        if field == DISTANCE_ORDERING:
            key = lambda r: (r.distance_km, r.pk)
        elif field == POPULAR_ORDERING:
            key = lambda r: (
                tuple(-(getattr(r, k, 0) or 0) for k in POPULAR_KEYS), r.pk
            )
        elif field == 'name':
            key = lambda r: (fold_text(r.name), r.pk)
        else:
            attribute = ORDERING_FIELDS[field]
            # Değeri olmayanlar (ör. menüsüz restoranın fiyatı) her yönde sona.
            known = [r for r in restaurants if getattr(r, attribute) is not None]
            unknown = [r for r in restaurants if getattr(r, attribute) is None]
            known.sort(key=lambda r: (getattr(r, attribute), r.pk), reverse=descending)
            return known + sorted(unknown, key=lambda r: r.pk)

        return sorted(restaurants, key=key, reverse=descending)
