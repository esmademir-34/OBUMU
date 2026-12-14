"""2. aşama: çalışma saatleri, şu an açık, fiyat/popüler/karışık sıralama."""
from datetime import datetime, time
from decimal import Decimal
from io import StringIO
from unittest import mock
from zoneinfo import ZoneInfo

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from favorites.models import Favorite
from products.models import Category, MenuItem, Product
from stats.models import RestaurantClick

from .hours import is_open_at, parse_opening_hours
from .models import OpeningHour, Restaurant

IST = ZoneInfo("Europe/Istanbul")
_real_localtime = timezone.localtime


def at(year, month, day, hour, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=IST)


def frozen(moment):
    """timezone.localtime()'ı (argümansız çağrıyı) sabit bir ana dondurur."""
    def fake(value=None, *args, **kwargs):
        if value is None:
            return moment
        return _real_localtime(value, *args, **kwargs)
    return mock.patch("django.utils.timezone.localtime", side_effect=fake)


def make_restaurant(name, **extra):
    return Restaurant.objects.create(name=name, address=f"{name} adresi", **extra)


def hours(restaurant, rows):
    OpeningHour.objects.bulk_create(
        OpeningHour(restaurant=restaurant, weekday=d, opens=o, closes=c)
        for d, o, c in rows
    )


# 15 Aralık 2026 Salı (weekday=1)
TUESDAY = (2026, 12, 15)


class ParseOpeningHoursTests(TestCase):
    def test_every_day_prefix(self):
        for text in ("Her gün 09:00 - 00:00", "Her gün: 09:00 - 00:00", "her gun 09:00-00:00"):
            rows = parse_opening_hours(text)
            self.assertEqual(len(rows), 7, text)
            self.assertEqual(rows[0][1:], (time(9, 0), time(0, 0)), text)

    def test_simple_range_every_day(self):
        rows = parse_opening_hours("08:30 - 23:30")
        self.assertEqual(len(rows), 7)
        self.assertEqual(rows[0], (0, time(8, 30), time(23, 30)))

    def test_overnight_and_midnight(self):
        self.assertEqual(parse_opening_hours("17:00 - 04:00")[0][1:],
                         (time(17), time(4)))
        self.assertEqual(parse_opening_hours("09:00 - 00:00")[0][1:],
                         (time(9), time(0)))

    def test_24_hours(self):
        rows = parse_opening_hours("7/24 açık")
        self.assertEqual(len(rows), 7)
        self.assertEqual(rows[0][1:], (time(0), time(0)))

    def test_sunday_closed(self):
        for text in ("08:00 - 20:00 (Pazar günü kapalı)",
                     "10:30 - 21:00 (Pazar günleri kapalı)"):
            with self.subTest(text=text):
                rows = parse_opening_hours(text)
                self.assertEqual([d for d, *_ in rows], [0, 1, 2, 3, 4, 5])

    def test_weekday_saturday_sunday(self):
        rows = parse_opening_hours(
            "Hafta içi: 07:00 - 20:30 / Cumartesi: 07:00 - 17:00 / Pazar: Kapalı"
        )
        self.assertEqual(len(rows), 6)
        self.assertIn((5, time(7), time(17)), rows)
        self.assertNotIn(6, [d for d, *_ in rows])

    def test_ambiguous_texts_are_not_guessed(self):
        for text in (
            "Yaz: 08:00 - 00:00 / Kış: 08:00 - 23:00",
            "Kış: 12:00 - 00:00 / Yaz: 12:00 - 01:00",
            "Her gün 09:00 - 22:00 / 00:00 (teyit bekliyor)",
            "bazen açık",
            "",
            None,
            "25:00 - 26:00",
        ):
            with self.subTest(text=text):
                self.assertIsNone(parse_opening_hours(text))


class IsOpenAtTests(TestCase):
    def test_normal_day(self):
        rows = [(1, time(9), time(22))]
        self.assertTrue(is_open_at(rows, at(*TUESDAY, 9)))
        self.assertTrue(is_open_at(rows, at(*TUESDAY, 21, 59)))
        self.assertFalse(is_open_at(rows, at(*TUESDAY, 22)))
        self.assertFalse(is_open_at(rows, at(*TUESDAY, 8, 59)))

    def test_overnight_continues_into_next_morning(self):
        rows = [(1, time(17), time(4))]  # Salı 17:00 → Çarşamba 04:00
        self.assertTrue(is_open_at(rows, at(*TUESDAY, 23)))
        self.assertTrue(is_open_at(rows, at(2026, 12, 16, 3, 59)))
        self.assertFalse(is_open_at(rows, at(2026, 12, 16, 4)))
        self.assertFalse(is_open_at(rows, at(*TUESDAY, 3)))  # Pazartesi kaydı yok

    def test_closes_at_midnight(self):
        rows = [(1, time(9), time(0))]
        self.assertTrue(is_open_at(rows, at(*TUESDAY, 23, 59)))
        self.assertFalse(is_open_at(rows, at(2026, 12, 16, 0, 1)))

    def test_24_hours(self):
        rows = [(d, time(0), time(0)) for d in range(7)]
        for hour in (0, 3, 12, 23):
            self.assertTrue(is_open_at(rows, at(*TUESDAY, hour)))

    def test_day_without_row_is_closed_and_no_rows_is_unknown(self):
        self.assertFalse(is_open_at([(0, time(9), time(22))], at(*TUESDAY, 12)))
        self.assertIsNone(is_open_at([], at(*TUESDAY, 12)))


class IsOpenApiTests(APITestCase):
    url = "/api/restaurants/"

    def setUp(self):
        self.open_now = make_restaurant("Açık")
        hours(self.open_now, [(1, time(9), time(22))])
        self.closed_now = make_restaurant("Kapalı")
        hours(self.closed_now, [(1, time(17), time(23))])
        self.unknown = make_restaurant("Bilinmiyor")  # saat girilmemiş

    def names(self, **params):
        with frozen(at(*TUESDAY, 12)):
            body = self.client.get(self.url, {"ordering": "name", **params}).json()
        return [r["name"] for r in body["results"]]

    def test_filter_open_and_closed_excludes_unknown(self):
        self.assertEqual(self.names(is_open="true"), ["Açık"])
        self.assertEqual(self.names(is_open="false"), ["Kapalı"])
        self.assertEqual(len(self.names()), 3)

    def test_records_show_is_open_and_hours(self):
        with frozen(at(*TUESDAY, 12)):
            results = self.client.get(self.url).json()["results"]
        by_name = {r["name"]: r for r in results}

        self.assertTrue(by_name["Açık"]["is_open"])
        self.assertFalse(by_name["Kapalı"]["is_open"])
        self.assertIsNone(by_name["Bilinmiyor"]["is_open"])
        self.assertEqual(
            by_name["Açık"]["hours"],
            [{"weekday": 1, "weekday_name": "Salı", "opens": "09:00", "closes": "22:00"}],
        )
        self.assertEqual(by_name["Bilinmiyor"]["hours"], [])

    def test_is_open_combines_with_other_filters(self):
        self.open_now.has_delivery = True
        self.open_now.save()
        self.assertEqual(self.names(is_open="true", has_delivery="false"), [])


class OrderingTests(APITestCase):
    url = "/api/restaurants/"

    def names(self, **params):
        return [r["name"] for r in self.client.get(self.url, params).json()["results"]]

    def test_cheapest_first_and_no_menu_last(self):
        category = Category.objects.create(name="Döner")
        product = Product.objects.create(category=category, name="Tavuk Döner")
        ucuz, pahali = make_restaurant("Ucuz"), make_restaurant("Pahalı")
        make_restaurant("Menüsüz")
        for restaurant, price in ((ucuz, "80"), (ucuz, "100"), (pahali, "200")):
            MenuItem.objects.create(
                restaurant=restaurant, product=product, price=Decimal(price)
            )

        ucuz.refresh_from_db()
        self.assertEqual(ucuz.average_price, Decimal("90.00"))  # menüden otomatik

        self.assertEqual(self.names(ordering="average_price"),
                         ["Ucuz", "Pahalı", "Menüsüz"])
        self.assertEqual(self.names(ordering="-average_price"),
                         ["Pahalı", "Ucuz", "Menüsüz"])

    def test_price_updates_when_menu_changes(self):
        category = Category.objects.create(name="Çorba")
        product = Product.objects.create(category=category, name="Mercimek")
        restaurant = make_restaurant("R")
        item = MenuItem.objects.create(
            restaurant=restaurant, product=product, price=Decimal("50")
        )

        item.is_available = False
        item.save()
        restaurant.refresh_from_db()
        self.assertIsNone(restaurant.average_price)

    def test_popular(self):
        user = User.objects.create_user("u", "u@example.com", "x")
        a = make_restaurant("A", total_reviews=1)
        b = make_restaurant("B", total_reviews=5)
        c = make_restaurant("C", total_reviews=1)
        Favorite.objects.create(user=user, restaurant=c)   # eşitlikte favori
        RestaurantClick.objects.create(restaurant=a)

        self.assertEqual(self.names(ordering="popular"), ["B", "C", "A"])
        self.assertEqual(self.client.get(self.url, {"ordering": "-popular"}).status_code, 400)

    def test_popular_with_location(self):
        make_restaurant("Az", total_reviews=1, latitude=Decimal("36.6"),
                        longitude=Decimal("34.3"))
        make_restaurant("Çok", total_reviews=9, latitude=Decimal("36.7"),
                        longitude=Decimal("34.3"))
        body = self.client.get(
            self.url, {"lat": "36.6", "lon": "34.3", "ordering": "popular"}
        ).json()
        self.assertEqual([r["name"] for r in body["results"]], ["Çok", "Az"])

    def test_default_is_mixed_stable_within_a_day_and_changes_by_day(self):
        for i in range(12):
            make_restaurant(f"R{i:02d}")

        def ids(day):
            with frozen(at(2026, 12, day, 12)):
                return [r["id"] for r in self.client.get(
                    self.url, {"page_size": 100}).json()["results"]]

        first = ids(15)
        self.assertEqual(first, ids(15))          # aynı gün aynı sıra
        self.assertNotEqual(first, ids(16))       # ertesi gün farklı
        self.assertNotEqual(first, sorted(first))  # gerçekten karışık
        self.assertEqual(sorted(first), sorted(ids(16)))


class ImportOpeningHoursCommandTests(TestCase):
    def setUp(self):
        call_command("import_restaurants", "--apply", stdout=StringIO())

    def test_dry_run_writes_nothing(self):
        out = StringIO()
        call_command("import_opening_hours", stdout=out)
        self.assertEqual(OpeningHour.objects.count(), 0)
        self.assertIn("DRY-RUN", out.getvalue())

    def test_apply_parses_bundled_data_and_reports_rest(self):
        out = StringIO()
        call_command("import_opening_hours", "--apply", stdout=out)

        text = out.getvalue()
        self.assertIn("30 restoran ayrıştırıldı", text)
        self.assertIn("5 elle girilmeli", text)
        self.assertEqual(
            Restaurant.objects.filter(hours__isnull=False).distinct().count(), 30
        )

        # Tekrar çalıştırınca saatli restoranlara dokunmaz, çift kayıt olmaz.
        before = OpeningHour.objects.count()
        call_command("import_opening_hours", "--apply", stdout=StringIO())
        self.assertEqual(OpeningHour.objects.count(), before)


class CardFieldsTests(APITestCase):
    """Hazal'ın restoran kartında kullandığı alanlar herkese açık listede var."""

    url = "/api/restaurants/"
    CARD_FIELDS = {"id", "name", "district", "average_rating", "total_reviews",
                   "starting_price", "cover_image", "is_open", "has_delivery"}

    def test_card_fields_public_and_starting_price_is_cheapest_available(self):
        category = Category.objects.create(name="Döner")
        product = Product.objects.create(category=category, name="Tavuk Döner")
        r = make_restaurant("Menülü", latitude=Decimal("36.6"), longitude=Decimal("34.3"))
        make_restaurant("Menüsüz")
        MenuItem.objects.create(restaurant=r, product=product, price=Decimal("120.50"))
        MenuItem.objects.create(restaurant=r, product=product, price=Decimal("95"))
        MenuItem.objects.create(restaurant=r, product=product, price=Decimal("10"),
                                is_available=False)  # satışta değil, sayılmaz

        results = self.client.get(self.url, {"ordering": "name"}).json()["results"]

        for record in results:
            self.assertTrue(self.CARD_FIELDS <= set(record), set(record))
        by_name = {x["name"]: x for x in results}
        self.assertEqual(by_name["Menülü"]["starting_price"], 95.0)
        self.assertIsNone(by_name["Menüsüz"]["starting_price"])

    def test_detail_has_location_for_map(self):
        r = make_restaurant("R", latitude=Decimal("36.6012345"),
                            longitude=Decimal("34.3098765"))
        self.client.force_authenticate(User.objects.create_user("u", "u@e.com", "x"))
        body = self.client.get(f"{self.url}{r.pk}/").json()
        self.assertEqual((body["latitude"], body["longitude"]), (36.6012345, 34.3098765))
        self.assertIn("starting_price", body)


class RecalculateStatsCommandTests(TestCase):
    def test_fixes_values_written_directly_with_sql(self):
        category = Category.objects.create(name="Pide")
        product = Product.objects.create(category=category, name="Kıymalı Pide")
        restaurant = make_restaurant("R")
        MenuItem.objects.bulk_create([  # bulk_create sinyal çalıştırmaz (SQL ile giriş gibi)
            MenuItem(restaurant=restaurant, product=product, price=Decimal("100")),
            MenuItem(restaurant=restaurant, product=product, price=Decimal("150")),
        ])
        restaurant.refresh_from_db()
        self.assertIsNone(restaurant.average_price)

        call_command("recalculate_restaurant_stats", stdout=StringIO())  # dry-run
        restaurant.refresh_from_db()
        self.assertIsNone(restaurant.average_price)

        out = StringIO()
        call_command("recalculate_restaurant_stats", "--apply", stdout=out)
        restaurant.refresh_from_db()
        self.assertEqual(restaurant.average_price, Decimal("125.00"))
        self.assertIn("1 tanesinde değişiklik", out.getvalue())
