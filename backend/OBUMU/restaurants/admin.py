from django.contrib import admin

from .models import OpeningHour, Restaurant


class OpeningHourInline(admin.TabularInline):
    model = OpeningHour
    extra = 0
    verbose_name_plural = (
        "Çalışma saatleri (kapanış açılıştan önceyse gece yarısını geçer; "
        "açılış = kapanış ise 24 saat; kaydı olmayan gün kapalı)"
    )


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
    inlines = [OpeningHourInline]

    # Puan ve yorum sayısı yorumlardan, ortalama fiyat menüden otomatik
    # hesaplanır; elle değiştirilip tutarsızlık yaratılmasın.
    readonly_fields = (
        'average_rating',
        'total_reviews',
        'average_price',
        'created_at',
        'updated_at',
    )
