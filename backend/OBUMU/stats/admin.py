from django.contrib import admin

from .models import RestaurantClick, SiteVisit


@admin.register(SiteVisit)
class SiteVisitAdmin(admin.ModelAdmin):
    list_display = ("date", "visitor_id", "created_at")
    list_filter = ("date",)


@admin.register(RestaurantClick)
class RestaurantClickAdmin(admin.ModelAdmin):
    list_display = ("restaurant", "user", "created_at")
    list_filter = ("restaurant",)
