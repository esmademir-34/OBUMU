from django.contrib import admin

from audit.admin import AuditedModelAdmin

from .models import Review, ReviewPhoto


class ReviewPhotoInline(admin.TabularInline):
    model = ReviewPhoto
    extra = 0


@admin.register(Review)
class ReviewAdmin(AuditedModelAdmin):
    list_display = (
        "restaurant", "user", "average_score", "score_overall", "is_removed",
        "created_at",
    )
    list_filter = ("is_removed", "restaurant")
    search_fields = ("comment", "user__username", "restaurant__name")
    autocomplete_fields = ("restaurant", "user")
    readonly_fields = ("is_removed", "removed_at", "created_at", "updated_at")
    inlines = [ReviewPhotoInline]
    actions = ["remove", "restore"]

    @admin.action(description="Seçili yorumları kaldır (gizle)")
    def remove(self, request, queryset):
        from moderation.services import remove_review
        for review in queryset:
            remove_review(review, request.user)
        self.message_user(request, "Yorumlar kaldırıldı.")

    @admin.action(description="Seçili yorumları geri yükle")
    def restore(self, request, queryset):
        from moderation.services import restore_review
        for review in queryset:
            restore_review(review, request.user)
        self.message_user(request, "Yorumlar geri yüklendi.")
