from django.contrib import admin

from .models import Review, ReviewPhoto


class ReviewPhotoInline(admin.TabularInline):
    model = ReviewPhoto
    extra = 0


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = (
        "restaurant", "user", "average_score", "score_overall", "created_at",
    )
    list_filter = ("restaurant",)
    search_fields = ("comment", "user__username", "restaurant__name")
    autocomplete_fields = ("restaurant", "user")
    readonly_fields = ("created_at", "updated_at")
    inlines = [ReviewPhotoInline]
