from django.contrib import admin

from audit.admin import AuditedModelAdmin

from .models import Category, MenuItem, Product


class ProductInline(admin.TabularInline):
    model = Product
    extra = 1


@admin.register(Category)
class CategoryAdmin(AuditedModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)
    inlines = [ProductInline]


@admin.register(Product)
class ProductAdmin(AuditedModelAdmin):
    list_display = ("name", "category", "contents")
    list_filter = ("category",)
    search_fields = ("name",)
    autocomplete_fields = ("includes",)

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("includes")

    @admin.display(description="İçerdiği çeşitler")
    def contents(self, obj):
        return ", ".join(p.name for p in obj.includes.all()) or "—"

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        form.instance.includes.remove(form.instance)  # menü kendini içeremez


@admin.register(MenuItem)
class MenuItemAdmin(AuditedModelAdmin):
    list_display = (
        "restaurant", "display_name", "product", "price", "grams", "is_available",
    )
    list_filter = ("is_available", "product__category", "restaurant")
    search_fields = ("name", "product__name", "restaurant__name")
    autocomplete_fields = ("restaurant", "product")
