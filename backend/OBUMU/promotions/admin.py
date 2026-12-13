from django.contrib import admin, messages

from audit.admin import AuditedModelAdmin

from . import services
from .models import Campaign, SponsorApplication, Sponsorship


def run(modeladmin, request, queryset, service, verb):
    done = 0
    for obj in queryset:
        try:
            service(obj, request.user)
            done += 1
        except services.PromotionError as exc:
            modeladmin.message_user(request, str(exc), messages.ERROR)
    if done:
        modeladmin.message_user(request, f"{done} kayıt {verb}.", messages.SUCCESS)


@admin.register(Campaign)
class CampaignAdmin(AuditedModelAdmin):
    list_display = ("title", "restaurant", "starts_at", "ends_at", "status", "live")
    list_filter = ("status", "restaurant")
    search_fields = ("title", "restaurant__name")
    readonly_fields = ("restaurant", "created_by", "status", "reviewed_by", "reviewed_at",
                       "removed_at", "created_at")
    actions = ["approve", "reject", "remove"]

    @admin.display(boolean=True, description="Şu an yayında")
    def live(self, obj):
        return obj.is_live

    def has_add_permission(self, request):
        return False  # kampanyayı işletme oluşturur

    @admin.action(description="Seçili kampanyaları onayla")
    def approve(self, request, queryset):
        run(self, request, queryset, services.approve_campaign, "onaylandı")

    @admin.action(description="Seçili kampanyaları reddet")
    def reject(self, request, queryset):
        run(self, request, queryset, services.reject_campaign, "reddedildi")

    @admin.action(description="Seçili kampanyaları yayından kaldır")
    def remove(self, request, queryset):
        run(self, request, queryset, services.remove_campaign, "kaldırıldı")


@admin.register(SponsorApplication)
class SponsorApplicationAdmin(AuditedModelAdmin):
    list_display = ("restaurant", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("restaurant__name", "message")
    readonly_fields = ("restaurant", "created_by", "message", "status", "reviewed_by",
                       "reviewed_at", "created_at")
    actions = ["approve", "reject"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Seçili başvuruları onayla (Öne Çıkanlar'a ekle)")
    def approve(self, request, queryset):
        run(self, request, queryset, services.approve_sponsor, "onaylandı")

    @admin.action(description="Seçili başvuruları reddet")
    def reject(self, request, queryset):
        run(self, request, queryset, services.reject_sponsor, "reddedildi")


@admin.register(Sponsorship)
class SponsorshipAdmin(AuditedModelAdmin):
    list_display = ("restaurant", "is_active", "started_at", "ended_at")
    list_filter = ("is_active",)
    search_fields = ("restaurant__name",)
    autocomplete_fields = ("restaurant",)
    readonly_fields = ("ended_at",)
    actions = ["end"]

    @admin.action(description="Seçili sponsorlukları sonlandır")
    def end(self, request, queryset):
        run(self, request, queryset, services.end_sponsorship, "sonlandırıldı")
