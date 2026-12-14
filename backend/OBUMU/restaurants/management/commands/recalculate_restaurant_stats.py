"""Restoranların hesaplanan alanlarını menüden ve yorumlardan yeniden hesaplar.

Menüler veya yorumlar SQL/pgAdmin ile doğrudan veritabanına girildiğinde Django'nun
otomatik hesaplaması (sinyaller) çalışmaz; bu komut onu telafi eder. Yalnızca
average_price, average_rating ve total_reviews alanlarını günceller, başka hiçbir
şeye dokunmaz. Tekrar çalıştırmak zararsızdır.

    python manage.py recalculate_restaurant_stats           # DRY-RUN
    python manage.py recalculate_restaurant_stats --apply
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from products.signals import recalculate_average_price
from restaurants.models import Restaurant
from reviews.signals import recalculate_restaurant_rating

FIELDS = ("average_price", "average_rating", "total_reviews")


class Command(BaseCommand):
    help = "Ortalama fiyat, puan ve yorum sayısını yeniden hesaplar."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Veritabanına yaz.")

    def handle(self, *args, **options):
        with transaction.atomic():
            before = {r["id"]: r for r in Restaurant.objects.values("id", "name", *FIELDS)}
            for pk in before:
                recalculate_average_price(pk)
                recalculate_restaurant_rating(pk)
            after = {r["id"]: r for r in Restaurant.objects.values("id", *FIELDS)}

            changed = 0
            for pk, old in before.items():
                diffs = [f"{f}: {old[f]} → {after[pk][f]}" for f in FIELDS
                         if old[f] != after[pk][f]]
                if diffs:
                    changed += 1
                    self.stdout.write(f"  #{pk} {old['name']}: " + ", ".join(diffs))

            self.stdout.write(f"{len(before)} restoran, {changed} tanesinde değişiklik.")
            if not options["apply"]:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING(
                    "DRY-RUN: veritabanına yazılmadı. Uygulamak için --apply ekle."))
            else:
                self.stdout.write(self.style.SUCCESS("Güncellendi."))
