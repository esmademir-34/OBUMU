from django.apps import AppConfig


class ReviewsConfig(AppConfig):
    name = 'reviews'
    verbose_name = 'Yorumlar ve puanlar'

    def ready(self):
        from . import signals  # noqa: F401  (sinyalleri kaydeder)
