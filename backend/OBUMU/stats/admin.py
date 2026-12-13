from django.contrib import admin

from audit.admin import AuditedModelAdmin

from .models import RestaurantClick, SiteVisit


@admin.register(SiteVisit)
class SiteVisitAdmin(AuditedModelAdmin):
    list_display = ("date", "visitor_id", "created_at")
    list_filter = ("date",)


@admin.register(RestaurantClick)
class RestaurantClickAdmin(AuditedModelAdmin):
    list_display = ("restaurant", "user", "created_at")
    list_filter = ("restaurant",)
