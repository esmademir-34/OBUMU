from django.contrib import admin

from audit.admin import AuditedModelAdmin

from .models import Feedback


@admin.register(Feedback)
class FeedbackAdmin(AuditedModelAdmin):
    list_display = ("created_at", "category", "status", "short_message", "page_url", "user")
    list_filter = ("status", "category", "created_at")
    list_editable = ("status",)
    search_fields = ("message", "email", "page_url", "user__username")
    readonly_fields = ("category", "message", "email", "page_url", "user", "created_at")
    fields = ("status", "admin_note") + readonly_fields
    date_hierarchy = "created_at"
    actions = ["mark_in_progress", "mark_resolved"]

    @admin.display(description="Mesaj")
    def short_message(self, obj):
        return obj.message[:80] + ("…" if len(obj.message) > 80 else "")

    def has_add_permission(self, request):
        return False  # bildirimler siteden gelir

    def _set_status(self, request, queryset, value, label):
        for obj in queryset:
            if obj.status != value:
                obj.status = value
                self.save_model(request, obj, None, True)  # işlem kaydına düşer
        self.message_user(request, f"{queryset.count()} bildirim: {label}.")

    @admin.action(description="Seçilenleri 'İnceleniyor' yap")
    def mark_in_progress(self, request, queryset):
        self._set_status(request, queryset, Feedback.STATUS_IN_PROGRESS, "İnceleniyor")

    @admin.action(description="Seçilenleri 'Çözüldü' yap")
    def mark_resolved(self, request, queryset):
        self._set_status(request, queryset, Feedback.STATUS_RESOLVED, "Çözüldü")
