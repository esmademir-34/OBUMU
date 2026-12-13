"""Restoranların serbest metin çalışma saatlerini yapılandırılmış kayda çevirir.

    python manage.py import_opening_hours            # DRY-RUN: hiçbir şey yazmaz
    python manage.py import_opening_hours --apply    # ayrıştırılabilenleri yazar

Güvenlik: zaten yapılandırılmış saati olan restorana DOKUNMAZ (yönetici veya
işletme elle girmiş olabilir). Anlamı kesin olmayan metinler (mevsimlik,
"teyit bekliyor") yazılmaz, elle girilmek üzere listelenir.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from restaurants.hours import WEEKDAY_NAMES, parse_opening_hours
from restaurants.models import OpeningHour, Restaurant


class Command(BaseCommand):
    help = "Serbest metin çalışma saatlerini OpeningHour kayıtlarına çevirir."

    def add_arguments(self, parser):
        parser.add_argument(
            "--apply", action="store_true", help="Değişiklikleri veritabanına yaz."
        )

    def handle(self, *args, **options):
        planned, skipped, unparsed = [], [], []

        for restaurant in Restaurant.objects.order_by("id"):
            if restaurant.hours.exists():
                skipped.append(restaurant)
                continue

            rows = parse_opening_hours(restaurant.opening_hours)
            if rows is None:
                unparsed.append(restaurant)
            else:
                planned.append((restaurant, rows))

        self.stdout.write(
            f"{len(planned)} restoran ayrıştırıldı, {len(skipped)} zaten saatli "
            f"(dokunulmadı), {len(unparsed)} elle girilmeli."
        )

        for restaurant in unparsed:
            self.stdout.write(self.style.WARNING(
                f"  Elle girilmeli: #{restaurant.pk} {restaurant.name}: "
                f"{restaurant.opening_hours!r}"
            ))

        if options["verbosity"] > 1:
            for restaurant, rows in planned:
                days = ", ".join(
                    f"{WEEKDAY_NAMES[d][:3]} {o:%H:%M}-{c:%H:%M}" for d, o, c in rows
                )
                self.stdout.write(f"  #{restaurant.pk} {restaurant.name}: {days}")

        if not options["apply"]:
            self.stdout.write(self.style.NOTICE(
                "DRY-RUN: veritabanına yazılmadı. Uygulamak için --apply ekle."
            ))
            return

        with transaction.atomic():
            OpeningHour.objects.bulk_create([
                OpeningHour(restaurant=restaurant, weekday=d, opens=o, closes=c)
                for restaurant, rows in planned
                for d, o, c in rows
            ])

        self.stdout.write(self.style.SUCCESS(
            f"{len(planned)} restoranın çalışma saatleri eklendi."
        ))
