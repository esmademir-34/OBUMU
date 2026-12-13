from django.contrib import admin

from .models import Restaurant


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'district',
        'phone',
        'has_delivery',
        'average_rating',
        'total_reviews',
        'is_active',
    )
    list_filter = ('is_active', 'has_delivery', 'city', 'district')
    search_fields = ('name', 'address', 'phone', 'package_phone')
    ordering = ('name',)

    # Yorum/puan modülü gelince bu değerler yorumlardan hesaplanacak; elle
    # değiştirilip tutarsızlık yaratılmasın.
    readonly_fields = (
        'average_rating',
        'total_reviews',
        'created_at',
        'updated_at',
    )
