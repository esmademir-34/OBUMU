import json

from django.contrib import admin, messages
from django.utils.html import format_html, format_html_join

from audit.admin import AuditedModelAdmin
from audit.utils import log_admin_action

from . import changes as change_service
from .models import BusinessApplication, ChangeRecord, RestaurantManager
from .services import ApplicationError, approve_application, reject_application


@admin.register(BusinessApplication)
class BusinessApplicationAdmin(AuditedModelAdmin):
    list_display = ("restaurant_name", "contact_first_name", "contact_last_name",
                    "phone", "status", "phone_verified", "created_at")
    list_filter = ("status", "phone_verified")
    search_fields = ("restaurant_name", "phone", "email", "applicant__username")
    autocomplete_fields = ("restaurant",)
    readonly_fields = ("applicant", "status", "reviewed_by", "reviewed_at", "created_at")
    fieldsets = (
        ("Başvuru", {"fields": (
            "applicant", "restaurant_name", "contact_first_name", "contact_last_name",
            "phone", "email", "address", "description", "created_at",
        )}),
        ("İnceleme", {
            "fields": ("phone_verified", "restaurant", "admin_note", "status",
                       "reviewed_by", "reviewed_at"),
            "description": (
                "1) İşletmeyi telefonla arayıp doğrulayın ve 'Telefonla doğrulandı'yı "
                "işaretleyin. 2) Restoran zaten listede varsa 'Bağlanan restoran'dan "
                "seçin; boş bırakırsanız yeni restoran açılır (konumu sonra girilmeli). "
                "3) Kaydedin, sonra listede başvuruyu seçip 'Onayla' işlemini çalıştırın."
            ),
        }),
    )
    actions = ["approve", "reject"]

    @admin.action(description="Seçili başvuruları onayla")
    def approve(self, request, queryset):
        self._run(request, queryset, approve_application, "onaylandı")

    @admin.action(description="Seçili başvuruları reddet")
    def reject(self, request, queryset):
        self._run(request, queryset, reject_application, "reddedildi")

    def _run(self, request, queryset, service, verb):
        done = 0
        for application in queryset:
            try:
                service(application, request.user)
                done += 1
            except ApplicationError as exc:
                self.message_user(request, str(exc), messages.ERROR)
        if done:
            self.message_user(request, f"{done} başvuru {verb}.", messages.SUCCESS)


@admin.register(RestaurantManager)
class RestaurantManagerAdmin(AuditedModelAdmin):
    list_display = ("user", "restaurant", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("user__username", "restaurant__name")
    autocomplete_fields = ("user", "restaurant")


@admin.register(ChangeRecord)
class ChangeRecordAdmin(admin.ModelAdmin):
    """Yöneticiye düşen işletme değişikliği bildirimleri (madde 9)."""

    list_display = ("created_at", "restaurant", "actor_username", "summary_text",
                    "is_read", "reverted_at")
    list_filter = ("is_read", ("reverted_at", admin.EmptyFieldListFilter),
                   "target_type", "restaurant")
    search_fields = ("restaurant__name", "actor_username")
    readonly_fields = ("restaurant", "actor", "actor_username", "target_type",
                       "target_id", "action", "pretty_changes", "created_at",
                       "is_read", "reverted_at", "reverted_by")
    exclude = ("changes",)
    actions = ["mark_read", "revert_changes"]

    @admin.display(description="Değişiklik")
    def summary_text(self, obj):
        return obj.summary()

    @admin.display(description="Eski → yeni")
    def pretty_changes(self, obj):
        if not obj.changes:
            return "-"
        rows = format_html_join(
            "",
            "<tr><td><b>{}</b></td><td>{}</td><td>→</td><td>{}</td></tr>",
            (
                (field,
                 json.dumps(values.get("old"), ensure_ascii=False),
                 json.dumps(values.get("new"), ensure_ascii=False))
                for field, values in obj.changes.items()
            ),
        )
        return format_html("<table>{}</table>", rows)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def change_view(self, request, object_id, form_url="", extra_context=None):
        # Bildirimi açmak onu okundu sayar.
        ChangeRecord.objects.filter(pk=object_id, is_read=False).update(is_read=True)
        return super().change_view(request, object_id, form_url, extra_context)

    @admin.action(description="Okundu olarak işaretle")
    def mark_read(self, request, queryset):
        count = queryset.filter(is_read=False).update(is_read=True)
        self.message_user(request, f"{count} bildirim okundu işaretlendi.")

    @admin.action(description="Seçili değişiklikleri geri al (en yeniden eskiye)")
    def revert_changes(self, request, queryset):
        done = 0
        for record in queryset.order_by("-created_at", "-id"):
            try:
                change_service.revert(record, request.user)
                done += 1
            except change_service.RevertError as exc:
                self.message_user(request, f"{record}: {exc}", messages.ERROR)
        if done:
            self.message_user(request, f"{done} değişiklik geri alındı.", messages.SUCCESS)


__all__ = ["log_admin_action"]
