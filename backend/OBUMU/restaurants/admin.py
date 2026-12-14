from django.contrib import admin

from audit.admin import AuditedModelAdmin

from .models import MAX_GALLERY_PHOTOS, OpeningHour, Restaurant, RestaurantPhoto


class OpeningHourInline(admin.TabularInline):
    model = OpeningHour
    extra = 0
    verbose_name_plural = (
        "Çalışma saatleri (kapanış açılıştan önceyse gece yarısını geçer; "
        "açılış = kapanış ise 24 saat; kaydı olmayan gün kapalı)"
    )



class RestaurantPhotoInline(admin.TabularInline):
    model = RestaurantPhoto
    extra = 1
    max_num = MAX_GALLERY_PHOTOS
    fields = ("image", "caption", "order")
    verbose_name_plural = f"Galeri (en fazla {MAX_GALLERY_PHOTOS} fotoğraf)"


@admin.register(Restaurant)
class RestaurantAdmin(AuditedModelAdmin):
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
    inlines = [OpeningHourInline, RestaurantPhotoInline]

    # Puan ve yorum sayısı yorumlardan, ortalama fiyat menüden otomatik
    # hesaplanır; elle değiştirilip tutarsızlık yaratılmasın.
    readonly_fields = (
        'average_rating',
        'total_reviews',
        'average_price',
        'created_at',
        'updated_at',
    )
