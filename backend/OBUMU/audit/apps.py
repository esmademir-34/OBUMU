from django.apps import AppConfig


class AuditConfig(AppConfig):
    name = 'audit'

    def ready(self):
        from . import privacy  # noqa: F401 — hesap silme sinyali
