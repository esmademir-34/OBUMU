from django.utils import timezone
from rest_framework import serializers

from .models import Restaurant


def _number(max_digits, decimal_places):
    # Decimal'i JSON'da string yerine sayı olarak ver (Leaflet/JS için kolay).
    return serializers.DecimalField(
        max_digits=max_digits,
        decimal_places=decimal_places,
        coerce_to_string=False,
        read_only=True,
    )


class RestaurantSerializer(serializers.ModelSerializer):
    latitude = _number(10, 7)
    longitude = _number(10, 7)
    average_rating = _number(3, 2)
    average_price = _number(10, 2)

    class Meta:
        model = Restaurant
        fields = [
            'id',
            'name',
            'description',
            'phone',
            'package_phone',
            'address',
            'city',
            'district',
            'latitude',
            'longitude',
            'cover_image',
            'has_delivery',
            'average_rating',
            'total_reviews',
            'average_price',
            'opening_hours',
            'delivery_hours',
            'created_at',
            'updated_at',
        ]
        read_only_fields = fields

    def to_representation(self, instance):
        data = super().to_representation(instance)

        # Kaç kişinin favorilediği herkese açık; kimin favorilediği asla dönmez.
        if hasattr(instance, 'favorites_count'):
            data['favorites_count'] = instance.favorites_count

        if hasattr(instance, 'click_count'):
            data['click_count'] = instance.click_count

        if hasattr(instance, 'starting_price'):
            price = instance.starting_price
            data['starting_price'] = float(price) if price is not None else None

        if hasattr(instance, 'is_sponsored'):
            data['is_sponsored'] = instance.is_sponsored

        # Yapılandırılmış çalışma saatleri ve şu anki durum (saat yoksa null).
        hours = list(instance.hours.all())
        data['hours'] = [
            {
                'weekday': h.weekday,
                'weekday_name': h.get_weekday_display(),
                'opens': h.opens.strftime('%H:%M'),
                'closes': h.closes.strftime('%H:%M'),
            }
            for h in hours
        ]
        data['is_open'] = instance.is_open_at(
            self.context.get('now') or timezone.localtime()
        )

        # Giriş yapan kullanıcı için "favorimde mi?" (girişsiz: false).
        if self.context.get('all_favorite'):
            data['is_favorite'] = True
        else:
            data['is_favorite'] = instance.pk in self.context.get('favorite_ids', set())

        if self.context.get('with_gallery'):
            request = self.context.get('request')

            def absolute(url):
                return request.build_absolute_uri(url) if request else url

            data['photos'] = [
                {'id': p.id, 'image': absolute(p.image.url), 'caption': p.caption}
                for p in instance.photos.all()
            ]

        # Konum verilmişse filtre katmanı `distance_km` ekler (km cinsinden).
        if hasattr(instance, 'distance_km'):
            data['distance_km'] = instance.distance_km

        return data
