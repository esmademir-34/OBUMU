from django.apps import AppConfig


class ProductsConfig(AppConfig):
    name = 'products'
    verbose_name = 'Ürünler ve menüler'

    def ready(self):
        from . import signals  # noqa: F401  (sinyalleri kaydeder)
