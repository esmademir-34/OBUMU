from django.apps import AppConfig


class AuditConfig(AppConfig):
    name = 'audit'

    def ready(self):
        from . import privacy, retention  # noqa: F401 — hesap silme ve saklama süresi sinyalleri
