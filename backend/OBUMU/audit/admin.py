"""Yönetici işlem kaydı (madde 14): AuditedModelAdmin'den türeyen her yönetici
sayfasında ekleme/değiştirme/silme eski ve yeni değerleriyle kaydedilir."""
import json

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html

from .models import AuditLog
from .privacy import DELETED_USERNAME
from .utils import diff, log_admin_action, snapshot


def _fields(obj):
    return [f.attname for f in obj._meta.concrete_fields]


class AuditedModelAdmin(admin.ModelAdmin):
    """Yönetici panelindeki her değişikliği AuditLog'a yazar."""

    audit_exclude = ("password", "last_login")

    def _snapshot(self, obj):
        return {k: v for k, v in snapshot(obj, _fields(obj)).items()
                if k not in self.audit_exclude}

    def save_model(self, request, obj, form, change):
        before = {}
        if change and obj.pk:
            original = type(obj).objects.filter(pk=obj.pk).first()
            before = self._snapshot(original) if original else {}

        super().save_model(request, obj, form, change)

        changes = diff(before, self._snapshot(obj))
        if changes or not change:
            log_admin_action(
                request.user, "update" if change else "create", obj, changes=changes
            )

    def _m2m_snapshot(self, obj):
        """{"alan": ["ad", ...]} — çoka çok alanlar (içerdiği çeşitler, gruplar)."""
        return {f.name: sorted(str(o) for o in getattr(obj, f.name).all())
                for f in obj._meta.many_to_many}

    def save_related(self, request, form, formsets, change):
        # Çoka çok alanlar save_model'den sonra, burada yazılır.
        # Yeni sorgu: nesnedeki prefetch önbelleği eski değerleri döndürmesin.
        def current():
            return self._m2m_snapshot(type(form.instance).objects.get(pk=form.instance.pk))

        before = current()
        super().save_related(request, form, formsets, change)
        changes = diff(before, current())
        if changes:
            log_admin_action(request.user, "update", form.instance, changes=changes)

    def delete_model(self, request, obj):
        old = self._snapshot(obj)
        repr_, type_, pk = str(obj), obj._meta.verbose_name, obj.pk
        super().delete_model(request, obj)
        log_admin_action(request.user, "delete", target_type=type_, target_id=pk,
                         target_repr=repr_, changes={"deleted": old})

    def delete_queryset(self, request, queryset):
        for obj in list(queryset):
            self.delete_model(request, obj)

    def save_formset(self, request, form, formset, change):
        before = {
            f.instance.pk: self._snapshot(f.instance)
            for f in formset.forms if f.instance.pk
        }
        super().save_formset(request, form, formset, change)

        parent = form.instance
        for obj in formset.new_objects:
            log_admin_action(request.user, "create", obj,
                             changes=diff({}, self._snapshot(obj)),
                             note=f"{parent} sayfasından")
        for obj, _fields_changed in formset.changed_objects:
            log_admin_action(request.user, "update", obj,
                             changes=diff(before.get(obj.pk, {}), self._snapshot(obj)),
                             note=f"{parent} sayfasından")
        for obj in formset.deleted_objects:
            log_admin_action(request.user, "delete", target_type=obj._meta.verbose_name,
                             target_id=obj.pk, target_repr=str(obj),
                             changes={"deleted": before.get(obj.pk, {})},
                             note=f"{parent} sayfasından")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Salt okunur: kayıtlar eklenemez, değiştirilemez, silinemez."""

    list_display = ("created_at", "admin_username", "action", "target_type",
                    "target_repr")
    list_filter = ("action", "target_type", "admin_username")
    search_fields = ("target_repr", "admin_username", "note")
    readonly_fields = [f.name for f in AuditLog._meta.fields] + ["pretty_changes"]
    exclude = ("changes",)

    @admin.display(description="Eski / yeni değerler")
    def pretty_changes(self, obj):
        return format_html(
            "<pre style='white-space:pre-wrap'>{}</pre>",
            json.dumps(obj.changes, ensure_ascii=False, indent=2),
        )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# Kullanıcı hesaplarındaki yönetici değişiklikleri de kaydedilsin (parola hariç).
admin.site.unregister(User)


@admin.register(User)
class AuditedUserAdmin(AuditedModelAdmin, UserAdmin):
    def delete_model(self, request, obj):
        # KVKK: silinen kişinin bilgileri silme kaydına yazılmaz, yalnızca numarası.
        pk = obj.pk
        admin.ModelAdmin.delete_model(self, request, obj)
        log_admin_action(request.user, "delete", target_type=obj._meta.verbose_name,
                         target_id=pk, target_repr=DELETED_USERNAME)
