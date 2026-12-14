from decimal import Decimal

from django.conf import settings
from rest_framework import serializers

from products.models import MenuItem, Product
from restaurants.models import Restaurant, RestaurantPhoto
from users.utils import normalize_phone

from .models import BusinessApplication

PHONE_ERROR = "Geçerli bir telefon numarası gir (en az 10 rakam, istersen başında +)."
MAX_PERIODS_PER_DAY = 3


def validate_image_size(value):
    max_bytes = settings.BUSINESS_PHOTO_MAX_BYTES
    if value is not None and value.size > max_bytes:
        raise serializers.ValidationError(
            f"Fotoğraf en fazla {max_bytes / (1024 * 1024):g} MB olabilir."
        )
    return value


def _clean_phone(value, *, allow_blank=False):
    if allow_blank and not (value or "").strip():
        return None
    phone = normalize_phone(value)
    if phone is None:
        raise serializers.ValidationError(PHONE_ERROR)
    return phone


class BusinessApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = BusinessApplication
        fields = [
            "id", "restaurant_name", "contact_first_name", "contact_last_name",
            "phone", "email", "address", "description",
            "status", "restaurant", "created_at",
        ]
        read_only_fields = ["id", "status", "restaurant", "created_at"]

    def validate_phone(self, value):
        return _clean_phone(value)

    def validate(self, attrs):
        for name in ("restaurant_name", "contact_first_name", "contact_last_name",
                     "address"):
            if name in attrs:
                attrs[name] = attrs[name].strip()
                if not attrs[name]:
                    raise serializers.ValidationError({name: "Boş olamaz."})
        return attrs


class BusinessRestaurantSerializer(serializers.ModelSerializer):
    """İşletmenin kendi restoranı: düzenleyebildiği alanlar + salt okunur özet."""

    cover_image = serializers.ImageField(
        required=False, allow_null=True, validators=[validate_image_size]
    )
    latitude = serializers.DecimalField(
        max_digits=10, decimal_places=7, required=False, allow_null=True,
        coerce_to_string=False, min_value=-90, max_value=90,
    )
    longitude = serializers.DecimalField(
        max_digits=10, decimal_places=7, required=False, allow_null=True,
        coerce_to_string=False, min_value=-180, max_value=180,
    )
    average_rating = serializers.DecimalField(
        max_digits=3, decimal_places=2, coerce_to_string=False, read_only=True
    )
    hours = serializers.SerializerMethodField()

    class Meta:
        model = Restaurant
        fields = [
            "id", "name", "description", "phone", "package_phone", "address",
            "latitude", "longitude", "has_delivery", "delivery_hours", "cover_image",
            "opening_hours", "hours", "average_rating", "total_reviews", "is_active",
        ]
        read_only_fields = [
            "id", "opening_hours", "average_rating", "total_reviews", "is_active",
        ]

    def get_hours(self, restaurant):
        return HoursSerializer.represent(restaurant)

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Boş olamaz.")
        return value

    def validate_address(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Boş olamaz.")
        return value

    def validate_phone(self, value):
        return _clean_phone(value, allow_blank=True)

    def validate_package_phone(self, value):
        return _clean_phone(value, allow_blank=True)


class HoursPeriodSerializer(serializers.Serializer):
    weekday = serializers.IntegerField(min_value=0, max_value=6)
    opens = serializers.TimeField(format="%H:%M", input_formats=["%H:%M"])
    closes = serializers.TimeField(format="%H:%M", input_formats=["%H:%M"])


class HoursSerializer(serializers.Serializer):
    """Haftalık çalışma saatlerinin tamamı (gönderilen liste eskisinin yerine geçer)."""

    hours = HoursPeriodSerializer(many=True)

    def validate_hours(self, periods):
        per_day = {}
        for period in periods:
            per_day.setdefault(period["weekday"], []).append(period)

        for day, items in per_day.items():
            if len(items) > MAX_PERIODS_PER_DAY:
                raise serializers.ValidationError(
                    f"Bir güne en fazla {MAX_PERIODS_PER_DAY} aralık girilebilir."
                )
            keys = {(p["opens"], p["closes"]) for p in items}
            if len(keys) != len(items):
                raise serializers.ValidationError("Aynı aralık iki kez girilmiş.")

        return periods

    @staticmethod
    def represent(restaurant):
        return [
            {
                "weekday": h.weekday,
                "weekday_name": h.get_weekday_display(),
                "opens": h.opens.strftime("%H:%M"),
                "closes": h.closes.strftime("%H:%M"),
            }
            for h in restaurant.hours.order_by("weekday", "opens")
        ]


class BusinessMenuItemSerializer(serializers.ModelSerializer):
    product = serializers.PrimaryKeyRelatedField(queryset=Product.objects.all())
    product_name = serializers.CharField(source="product.name", read_only=True)
    price = serializers.DecimalField(
        max_digits=10, decimal_places=2, min_value=Decimal("0.01"), coerce_to_string=False
    )
    grams = serializers.IntegerField(min_value=1, required=False, allow_null=True)
    image = serializers.ImageField(
        required=False, allow_null=True, validators=[validate_image_size]
    )

    class Meta:
        model = MenuItem
        fields = [
            "id", "product", "product_name", "name", "description", "price",
            "grams", "image", "is_available", "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]

    def validate_name(self, value):
        return value.strip()


__all__ = [
    "BusinessApplicationSerializer", "BusinessMenuItemSerializer",
    "BusinessRestaurantSerializer", "HoursSerializer",
]


class GalleryPhotoSerializer(serializers.ModelSerializer):
    image = serializers.ImageField(validators=[validate_image_size])
    order = serializers.IntegerField(min_value=0, max_value=1000, required=False)

    class Meta:
        model = RestaurantPhoto
        fields = ["id", "image", "caption", "order", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_caption(self, value):
        return value.strip()


class GalleryPhotoUpdateSerializer(GalleryPhotoSerializer):
    """Düzenlemede yalnızca açıklama ve sıra değişir (fotoğraf değişmez: sil + ekle)."""

    image = serializers.ImageField(read_only=True)

    class Meta(GalleryPhotoSerializer.Meta):
        read_only_fields = ["id", "image", "created_at"]
