from django.contrib import admin
from django.db.models import Count, Q

from audit.admin import AuditedModelAdmin

from .models import BannedWord, ReviewReport
from .services import keep_review, remove_review

GUIDE = ("Yorumu yalnızca kurallara aykırıysa (hakaret, küfür, tehdit, reklam, kişisel "
         "bilgi, yanıltıcı bilgi) kaldırın. Olumsuz olması tek başına kaldırma sebebi "
         "değildir. Kullanıcıya yasak veya ceza uygulanmaz.")


@admin.register(BannedWord)
class BannedWordAdmin(AuditedModelAdmin):
    list_display = ("word", "created_at")
    search_fields = ("word",)


@admin.register(ReviewReport)
class ReviewReportAdmin(admin.ModelAdmin):
    list_display = ("created_at", "review_restaurant", "review_excerpt", "reason",
                    "report_count", "status")
    list_filter = ("status", "reason")
    search_fields = ("review__comment", "review__restaurant__name", "note")
    readonly_fields = ("review", "review_text", "reporter", "reason", "note", "status",
                       "reviewed_by", "reviewed_at", "created_at")
    actions = ["keep", "remove"]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            "review__restaurant"
        ).annotate(
            _count=Count("review__reports", filter=Q(
                review__reports__status=ReviewReport.STATUS_PENDING))
        )

    fieldsets = (
        (None, {"fields": ("review", "review_text", "reporter", "reason", "note",
                           "status", "reviewed_by", "reviewed_at", "created_at"),
                "description": GUIDE}),
    )

    @admin.display(description="Restoran")
    def review_restaurant(self, obj):
        return obj.review.restaurant

    @admin.display(description="Yorum")
    def review_excerpt(self, obj):
        text = obj.review.comment
        return text if len(text) <= 80 else text[:77] + "..."

    @admin.display(description="Yorumun tamamı")
    def review_text(self, obj):
        return obj.review.comment

    @admin.display(description="Bekleyen şikâyet")
    def report_count(self, obj):
        return obj._count

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description="Yorumu bırak (kurallara uygun)")
    def keep(self, request, queryset):
        for review in {r.review for r in queryset}:
            keep_review(review, request.user)
        self.message_user(request, "Seçili şikâyetlerin yorumları bırakıldı.")

    @admin.action(description="Yorumu kaldır (kurallara aykırı)")
    def remove(self, request, queryset):
        for review in {r.review for r in queryset}:
            remove_review(review, request.user)
        self.message_user(request, "Seçili şikâyetlerin yorumları kaldırıldı.")
