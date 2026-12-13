from django.contrib import admin

from audit.admin import AuditedModelAdmin

from .models import Favorite


@admin.register(Favorite)
class FavoriteAdmin(AuditedModelAdmin):
    list_display = ("user", "restaurant", "created_at")
    list_filter = ("restaurant",)
    search_fields = ("user__username", "restaurant__name")
    autocomplete_fields = ("user", "restaurant")
