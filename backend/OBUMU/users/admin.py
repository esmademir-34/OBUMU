from django.contrib import admin

from .models import LegalConsent


@admin.register(LegalConsent)
class LegalConsentAdmin(admin.ModelAdmin):
    """Onay kayıtları kanıttır: yalnızca görüntülenir, değiştirilemez."""

    list_display = ("user", "version", "accepted_at")
    list_filter = ("version",)
    search_fields = ("user__username", "user__email")
    readonly_fields = ("user", "version", "accepted_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
