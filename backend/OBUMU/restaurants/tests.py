import json
import math
import tempfile
from decimal import Decimal
from io import StringIO
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from rest_framework.test import APITestCase

from .filters import fold_text, haversine_km
from .management.commands.import_restaurants import DEFAULT_FILE
from .models import Restaurant

# Erdemli merkezine yakın örnek nokta (kaynak verideki 1. restoranın koordinatı).
BASE_LAT = Decimal("36.6058924")
BASE_LON = Decimal("34.3109401")


def make_restaurant(name="Test Restoran", **overrides):
    data = {
        "name": name,
        "address": f"{name} adresi, Erdemli / Mersin",
        "latitude": BASE_LAT,
        "longitude": BASE_LON,
    }
    data.update(overrides)
    return Restaurant.objects.create(**data)


class FoldTextTests(TestCase):
    def test_turkish_characters_and_case_are_folded(self):
        self.assertEqual(fold_text("CİĞERCİ"), "cigerci")
        self.assertEqual(fold_text("Ciğerci"), "cigerci")
        self.assertEqual(fold_text("Kırmızı"), "kirmizi")
        self.assertEqual(fold_text("ŞÖLEN ÇORBA ÜÇ"), "solen corba uc")

    def test_empty_values(self):
        self.assertEqual(fold_text(None), "")
        self.assertEqual(fold_text(""), "")


class HaversineTests(TestCase):
    def test_zero_distance(self):
        self.assertAlmostEqual(haversine_km(36.6, 34.3, 36.6, 34.3), 0.0, places=6)

    def test_one_degree_of_latitude(self):
        # 1 enlem derecesi ≈ 111.19 km (R=6371.0088 km).
        expected = 6371.0088 * math.radians(1)
        self.assertAlmostEqual(haversine_km(36.0, 34.0, 37.0, 34.0), expected, places=3)


class RestaurantListTests(APITestCase):
    url = "/api/restaurants/"

    def test_list_is_public_and_paginated(self):
        make_restaurant("A")
        make_restaurant("B")

        response = self.client.get(self.url)  # kimlik bilgisi yok

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(body["count"], 2)
        self.assertIsNone(body["next"])
        self.assertIsNone(body["previous"])
        self.assertEqual(len(body["results"]), 2)

    def test_pagination_page_size(self):
        for i in range(5):
            make_restaurant(f"R{i}")

        body = self.client.get(self.url, {"page_size": 2}).json()

        self.assertEqual(body["count"], 5)
        self.assertEqual(len(body["results"]), 2)
        self.assertIsNotNone(body["next"])

        page3 = self.client.get(self.url, {"page_size": 2, "page": 3}).json()
        self.assertEqual(len(page3["results"]), 1)

    def test_page_size_is_capped(self):
        for i in range(3):
            make_restaurant(f"R{i}")
        response = self.client.get(self.url, {"page_size": 100000})
        self.assertEqual(response.status_code, 200)

    def test_inactive_restaurants_hidden(self):
        make_restaurant("Görünen")
        make_restaurant("Gizli", is_active=False)

        names = [r["name"] for r in self.client.get(self.url).json()["results"]]

        self.assertEqual(names, ["Görünen"])

    def test_result_fields_and_number_types(self):
        make_restaurant(
            "Kırmızı Tantuni",
            phone="0324 515 13 17",
            package_phone="0324 515 13 17",
            opening_hours="Her gün 09:00 - 22:00 (teyit bekliyor)",
            delivery_hours="10:00 - 20:00",
            has_delivery=True,
            average_rating=Decimal("4.50"),
            total_reviews=2,
        )

        item = self.client.get(self.url).json()["results"][0]

        self.assertEqual(item["name"], "Kırmızı Tantuni")
        self.assertEqual(item["district"], "Erdemli")
        self.assertEqual(item["city"], "Mersin")
        self.assertIsInstance(item["latitude"], float)
        self.assertAlmostEqual(item["latitude"], 36.6058924, places=7)
        self.assertAlmostEqual(item["longitude"], 34.3109401, places=7)
        self.assertEqual(item["average_rating"], 4.5)
        self.assertEqual(item["total_reviews"], 2)
        self.assertTrue(item["has_delivery"])
        self.assertIsNone(item["average_price"])  # uydurma fiyat yok
        self.assertIsNone(item["cover_image"])
        # Serbest metin saatler olduğu gibi (teyit notuyla) döner.
        self.assertIn("teyit bekliyor", item["opening_hours"])
        self.assertNotIn("distance_km", item)
        self.assertNotIn("is_active", item)

    def test_read_only_api_rejects_writes(self):
        restaurant = make_restaurant("A")
        # Giriş yapmış kullanıcı bile yazamaz (detay girişli olduğu için
        # girişsiz istek 405 yerine 401 alırdı).
        self.client.force_authenticate(
            User.objects.create_user("yazar", "yazar@example.com", "x")
        )
        for method, url in (
            ("post", self.url),
            ("put", f"{self.url}{restaurant.pk}/"),
            ("patch", f"{self.url}{restaurant.pk}/"),
            ("delete", f"{self.url}{restaurant.pk}/"),
        ):
            with self.subTest(method=method):
                response = getattr(self.client, method)(url, {"name": "x"}, format="json")
                self.assertEqual(response.status_code, 405)
        self.assertEqual(Restaurant.objects.count(), 1)

    # --- arama ---------------------------------------------------------
    def test_search_is_turkish_and_case_insensitive(self):
        make_restaurant("Ciğerci Ramazan")
        make_restaurant("Kırmızı Tantuni")
        make_restaurant("Rozzo Burger")

        def names(term):
            results = self.client.get(self.url, {"search": term}).json()["results"]
            return sorted(r["name"] for r in results)

        self.assertEqual(names("ciger"), ["Ciğerci Ramazan"])
        self.assertEqual(names("CİĞERCİ"), ["Ciğerci Ramazan"])
        self.assertEqual(names("KIRMIZI"), ["Kırmızı Tantuni"])
        self.assertEqual(names("kirmizi tantuni"), ["Kırmızı Tantuni"])
        self.assertEqual(names("tantuni kirmizi"), ["Kırmızı Tantuni"])
        self.assertEqual(names("yok boyle bir sey"), [])

    def test_search_covers_description_and_address(self):
        make_restaurant("A", description="Meşhur İskender kebap")
        make_restaurant("B", address="Alata Mah. Atatürk Cd., Erdemli / Mersin")

        by_description = self.client.get(self.url, {"search": "iskender"}).json()
        by_address = self.client.get(self.url, {"search": "alata"}).json()

        self.assertEqual([r["name"] for r in by_description["results"]], ["A"])
        self.assertEqual([r["name"] for r in by_address["results"]], ["B"])

    def test_blank_search_returns_everything(self):
        make_restaurant("A")
        make_restaurant("B")
        self.assertEqual(self.client.get(self.url, {"search": "  "}).json()["count"], 2)

    def test_search_with_sql_metacharacters_is_harmless(self):
        make_restaurant("A")
        response = self.client.get(self.url, {"search": "' OR 1=1 --"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 0)

    # --- filtreler -----------------------------------------------------
    def test_district_filter(self):
        make_restaurant("E1")
        make_restaurant("Y1", district="Yenişehir")

        body = self.client.get(self.url, {"district": "erdemli"}).json()

        self.assertEqual([r["name"] for r in body["results"]], ["E1"])

    def test_has_delivery_filter(self):
        make_restaurant("Var", has_delivery=True)
        make_restaurant("Yok", has_delivery=False)

        yes = self.client.get(self.url, {"has_delivery": "true"}).json()
        no = self.client.get(self.url, {"has_delivery": "false"}).json()

        self.assertEqual([r["name"] for r in yes["results"]], ["Var"])
        self.assertEqual([r["name"] for r in no["results"]], ["Yok"])

    def test_min_rating_filter(self):
        make_restaurant("İyi", average_rating=Decimal("4.5"))
        make_restaurant("Orta", average_rating=Decimal("3.0"))
        make_restaurant("Puansız")  # 0 = henüz puanlanmamış

        body = self.client.get(self.url, {"min_rating": "3.5"}).json()

        self.assertEqual([r["name"] for r in body["results"]], ["İyi"])

    def test_invalid_parameters_return_400_with_field_name(self):
        cases = {
            "has_delivery": "belki",
            "min_rating": "abc",
            "lat": "abc",
            "lon": "1e999",
            "radius": "-3",
            "ordering": "fiyat",
        }
        for name, value in cases.items():
            with self.subTest(param=name):
                response = self.client.get(self.url, {name: value})
                self.assertEqual(response.status_code, 400, response.content)
                self.assertIn(name, response.json())

    def test_min_rating_out_of_range(self):
        self.assertEqual(self.client.get(self.url, {"min_rating": "6"}).status_code, 400)
        self.assertEqual(self.client.get(self.url, {"min_rating": "-1"}).status_code, 400)

    def test_is_open_must_be_boolean(self):
        make_restaurant("A")
        response = self.client.get(self.url, {"is_open": "belki"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("is_open", response.json())

    def test_lat_without_lon_rejected(self):
        self.assertEqual(self.client.get(self.url, {"lat": "36.6"}).status_code, 400)
        self.assertEqual(self.client.get(self.url, {"lon": "34.3"}).status_code, 400)

    def test_radius_requires_location(self):
        self.assertEqual(self.client.get(self.url, {"radius": "5"}).status_code, 400)

    def test_lat_lon_range_validated(self):
        self.assertEqual(
            self.client.get(self.url, {"lat": "91", "lon": "34"}).status_code, 400
        )
        self.assertEqual(
            self.client.get(self.url, {"lat": "36", "lon": "181"}).status_code, 400
        )

    # --- sıralama ------------------------------------------------------
    def test_ordering_options(self):
        make_restaurant("B", average_rating=Decimal("2.0"), total_reviews=10)
        make_restaurant("A", average_rating=Decimal("5.0"), total_reviews=1)
        make_restaurant("C", average_rating=Decimal("3.0"), total_reviews=5)

        def names(ordering):
            body = self.client.get(self.url, {"ordering": ordering}).json()
            return [r["name"] for r in body["results"]]

        self.assertEqual(names("name"), ["A", "B", "C"])
        self.assertEqual(names("-name"), ["C", "B", "A"])
        self.assertEqual(names("-average_rating"), ["A", "C", "B"])
        self.assertEqual(names("average_rating"), ["B", "C", "A"])
        self.assertEqual(names("-total_reviews"), ["B", "C", "A"])

    def test_default_order_is_stable_for_pagination(self):
        for i in range(6):
            make_restaurant(f"R{i}")

        seen = []
        for page in (1, 2, 3):
            body = self.client.get(self.url, {"page_size": 2, "page": page}).json()
            seen += [r["id"] for r in body["results"]]

        self.assertEqual(len(seen), 6)
        self.assertEqual(len(set(seen)), 6)

    def test_ordering_distance_requires_location(self):
        self.assertEqual(self.client.get(self.url, {"ordering": "distance"}).status_code, 400)

    def test_filters_combine(self):
        make_restaurant("Kırmızı Tantuni", has_delivery=True, average_rating=Decimal("4"))
        make_restaurant("Kırmızı Döner", has_delivery=False, average_rating=Decimal("4"))
        make_restaurant("Mavi Tantuni", has_delivery=True, average_rating=Decimal("2"))

        body = self.client.get(
            self.url, {"search": "tantuni", "has_delivery": "true", "min_rating": "3"}
        ).json()

        self.assertEqual([r["name"] for r in body["results"]], ["Kırmızı Tantuni"])


class RestaurantDetailTests(APITestCase):
    def setUp(self):
        user = User.objects.create_user("detay", "detay@example.com", "x")
        self.client.force_authenticate(user)

    def test_detail_for_logged_in_user(self):
        restaurant = make_restaurant("Detay", description="Açıklama")

        response = self.client.get(f"/api/restaurants/{restaurant.pk}/")

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["id"], restaurant.pk)
        self.assertEqual(response.json()["description"], "Açıklama")

    def test_detail_is_public(self):
        restaurant = make_restaurant("Detay")
        self.client.force_authenticate(None)

        response = self.client.get(f"/api/restaurants/{restaurant.pk}/")

        self.assertEqual(response.status_code, 200, response.content)
        self.assertFalse(response.json()["is_favorite"])

    def test_unknown_id_is_404(self):
        self.assertEqual(self.client.get("/api/restaurants/9999/").status_code, 404)

    def test_inactive_restaurant_is_404(self):
        restaurant = make_restaurant("Gizli", is_active=False)
        self.assertEqual(self.client.get(f"/api/restaurants/{restaurant.pk}/").status_code, 404)

    def test_non_numeric_id_is_404(self):
        self.assertEqual(self.client.get("/api/restaurants/abc/").status_code, 404)


class RestaurantNearbyTests(APITestCase):
    url = "/api/restaurants/nearby/"

    def setUp(self):
        # 0.1° kuzey ≈ 11.12 km, 0.02° kuzey ≈ 2.22 km.
        self.here = make_restaurant("Burası")
        self.near = make_restaurant("Yakın", latitude=BASE_LAT + Decimal("0.02"))
        self.far = make_restaurant("Uzak", latitude=BASE_LAT + Decimal("0.1"))
        self.no_coords = make_restaurant("Konumsuz", latitude=None, longitude=None)

    def get(self, **params):
        params.setdefault("lat", str(BASE_LAT))
        params.setdefault("lon", str(BASE_LON))
        return self.client.get(self.url, params)

    def test_requires_lat_and_lon(self):
        self.assertEqual(self.client.get(self.url).status_code, 400)
        self.assertEqual(self.client.get(self.url, {"lat": "36.6"}).status_code, 400)

    def test_sorted_by_distance_with_distance_km(self):
        body = self.get().json()

        self.assertEqual([r["name"] for r in body["results"]], ["Burası", "Yakın", "Uzak"])
        distances = [r["distance_km"] for r in body["results"]]
        self.assertAlmostEqual(distances[0], 0.0, places=3)
        self.assertAlmostEqual(distances[1], 6371.0088 * math.radians(0.02), places=2)
        self.assertAlmostEqual(distances[2], 6371.0088 * math.radians(0.1), places=2)

    def test_radius_in_kilometres(self):
        names = lambda **p: [r["name"] for r in self.get(**p).json()["results"]]

        self.assertEqual(names(radius="1"), ["Burası"])
        self.assertEqual(names(radius="5"), ["Burası", "Yakın"])
        self.assertEqual(names(radius="12"), ["Burası", "Yakın", "Uzak"])

    def test_restaurants_without_coordinates_are_excluded(self):
        names = [r["name"] for r in self.get().json()["results"]]
        self.assertNotIn("Konumsuz", names)

    def test_inactive_excluded(self):
        self.near.is_active = False
        self.near.save()
        names = [r["name"] for r in self.get().json()["results"]]
        self.assertNotIn("Yakın", names)

    def test_other_filters_work_with_nearby(self):
        self.near.has_delivery = True
        self.near.save()
        names = [r["name"] for r in self.get(has_delivery="true").json()["results"]]
        self.assertEqual(names, ["Yakın"])

    def test_ordering_can_be_overridden(self):
        self.far.average_rating = Decimal("5")
        self.far.save()
        names = [r["name"] for r in self.get(ordering="-average_rating").json()["results"]]
        self.assertEqual(names[0], "Uzak")

    def test_pagination_works_on_nearby(self):
        body = self.get(page_size=2).json()
        self.assertEqual(body["count"], 3)
        self.assertEqual(len(body["results"]), 2)
        self.assertIsNotNone(body["next"])

    def test_list_endpoint_accepts_location_too(self):
        body = self.client.get(
            "/api/restaurants/",
            {"lat": str(BASE_LAT), "lon": str(BASE_LON), "radius": "5"},
        ).json()
        self.assertEqual([r["name"] for r in body["results"]], ["Burası", "Yakın"])
        self.assertIn("distance_km", body["results"][0])

    def test_nearby_is_public(self):
        self.assertEqual(self.get().status_code, 200)


class ImportRestaurantsCommandTests(TestCase):
    def run_command(self, *args):
        out, err = StringIO(), StringIO()
        call_command("import_restaurants", *args, stdout=out, stderr=err)
        return out.getvalue(), err.getvalue()

    def write_json(self, records):
        handle = tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        )
        json.dump(records, handle, ensure_ascii=False)
        handle.close()
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        return handle.name

    @staticmethod
    def record(restaurant_id=1, name="Test", **overrides):
        data = {
            "restaurant_id": restaurant_id,
            "name": name,
            "address": f"{name} adresi, Erdemli / Mersin",
            "phone": "0324 515 13 17",
            "latitude": "36.6058924",
            "longitude": "34.3109401",
            "average_price": None,
            "created_at": "2026-12-08 23:35:42.702461",
            "package_phone": None,
            "opening_hours": "Her gün 09:00 - 22:00 (teyit bekliyor)",
            "delivery_hours": None,
            "description": None,
            "has_delivery": True,
        }
        data.update(overrides)
        return data

    # --- paketli gerçek veri ------------------------------------------
    def test_bundled_file_exists_and_has_35_unique_records(self):
        data = json.loads(Path(DEFAULT_FILE).read_text(encoding="utf-8"))
        self.assertEqual(len(data), 35)
        self.assertEqual(len({r["restaurant_id"] for r in data}), 35)
        self.assertEqual(len({r["name"] for r in data}), 35)

    def test_dry_run_is_default_and_writes_nothing(self):
        out, _ = self.run_command()

        self.assertIn("DRY-RUN", out)
        self.assertIn("35 yeni", out)
        self.assertEqual(Restaurant.objects.count(), 0)

    def test_apply_imports_all_35_and_preserves_ids(self):
        self.run_command("--apply")

        self.assertEqual(Restaurant.objects.count(), 35)
        source = json.loads(Path(DEFAULT_FILE).read_text(encoding="utf-8"))
        self.assertEqual(
            set(Restaurant.objects.values_list("pk", flat=True)),
            {r["restaurant_id"] for r in source},
        )

        first = Restaurant.objects.get(pk=1)
        self.assertEqual(first.name, "Kırmızı Tantuni")
        self.assertEqual(first.latitude, Decimal("36.6058924"))
        self.assertEqual(first.longitude, Decimal("34.3109401"))
        self.assertEqual(first.package_phone, "0324 515 13 17")
        self.assertIn("teyit bekliyor", first.opening_hours)
        self.assertEqual(first.delivery_hours, "10:00 - 20:00")
        self.assertTrue(first.has_delivery)
        self.assertIsNone(first.average_price)  # kaynakta boş, uydurulmaz

    def test_all_35_have_coordinates_and_erdemli_address(self):
        self.run_command("--apply")
        for restaurant in Restaurant.objects.all():
            with self.subTest(name=restaurant.name):
                self.assertIsNotNone(restaurant.latitude)
                self.assertIsNotNone(restaurant.longitude)
                self.assertIn("Erdemli", restaurant.address)

    def test_apply_twice_does_not_duplicate(self):
        self.run_command("--apply")
        out, _ = self.run_command("--apply")

        self.assertEqual(Restaurant.objects.count(), 35)
        self.assertIn("0 yeni, 35 zaten mevcut", out)

    def test_existing_records_are_never_modified_or_deleted(self):
        existing = Restaurant.objects.create(
            id=1, name="Kırmızı Tantuni", address="Elle düzeltilmiş adres",
            phone="elle-yazilan", description="Elle yazılmış açıklama",
        )
        unrelated = Restaurant.objects.create(
            id=500, name="Bağımsız Restoran", address="X"
        )

        self.run_command("--apply")

        existing.refresh_from_db()
        self.assertEqual(existing.address, "Elle düzeltilmiş adres")
        self.assertEqual(existing.phone, "elle-yazilan")
        self.assertEqual(existing.description, "Elle yazılmış açıklama")
        self.assertTrue(Restaurant.objects.filter(pk=unrelated.pk).exists())
        self.assertEqual(Restaurant.objects.count(), 35 + 1)

    def test_id_conflict_with_different_restaurant_aborts_without_writing(self):
        Restaurant.objects.create(id=1, name="Başka Bir Restoran", address="X")

        with self.assertRaises(CommandError):
            self.run_command("--apply")

        self.assertEqual(Restaurant.objects.count(), 1)
        self.assertEqual(Restaurant.objects.get(pk=1).name, "Başka Bir Restoran")

    def test_same_name_and_address_under_other_id_is_skipped_not_duplicated(self):
        path = self.write_json([self.record(7, "Kırmızı Tantuni")])
        Restaurant.objects.create(
            id=99, name="kırmızı tantuni", address="Kırmızı Tantuni adresi, Erdemli / Mersin"
        )

        out, _ = self.run_command("--file", path, "--apply")

        self.assertIn("0 yeni", out)
        self.assertEqual(Restaurant.objects.count(), 1)

    # --- doğrulama -----------------------------------------------------
    def test_invalid_records_abort_everything(self):
        cases = {
            "boş ad": self.record(1, name=" "),
            "kötü koordinat": self.record(1, latitude="abc"),
            "aralık dışı enlem": self.record(1, latitude="95.0"),
            "kötü id": self.record(0),
            "bool olmayan has_delivery": self.record(1, has_delivery="evet"),
            "uzun telefon": self.record(1, phone="1" * 25),
        }
        for label, bad in cases.items():
            with self.subTest(case=label):
                path = self.write_json([self.record(2, "İyi Kayıt"), bad])
                with self.assertRaises(CommandError):
                    self.run_command("--file", path, "--apply")
                self.assertEqual(Restaurant.objects.count(), 0)

    def test_duplicate_ids_in_file_abort(self):
        path = self.write_json([self.record(1, "A"), self.record(1, "B")])
        with self.assertRaises(CommandError):
            self.run_command("--file", path, "--apply")
        self.assertEqual(Restaurant.objects.count(), 0)

    def test_missing_file_and_bad_json(self):
        with self.assertRaises(CommandError):
            self.run_command("--file", "/yok/boyle/dosya.json")

        handle = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        handle.write("{ bozuk")
        handle.close()
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        with self.assertRaises(CommandError):
            self.run_command("--file", handle.name)

    def test_blank_strings_become_null(self):
        path = self.write_json([self.record(3, "Boş Alanlar", description="  ", package_phone="")])
        self.run_command("--file", path, "--apply")

        restaurant = Restaurant.objects.get(pk=3)
        self.assertIsNone(restaurant.description)
        self.assertIsNone(restaurant.package_phone)

    def test_imported_data_is_served_by_api(self):
        self.run_command("--apply")

        body = self.client.get("/api/restaurants/", {"page_size": 100}).json()
        self.assertEqual(body["count"], 35)

        found = self.client.get("/api/restaurants/", {"search": "ciger"}).json()
        self.assertEqual(
            sorted(r["name"] for r in found["results"]),
            ["Ciğerci Bahattin", "Ciğerci Berkan", "Ciğerci Ramazan"],
        )

        near = self.client.get(
            "/api/restaurants/nearby/",
            {"lat": "36.6058924", "lon": "34.3109401", "radius": "0.5"},
        ).json()
        self.assertGreaterEqual(near["count"], 1)
        self.assertEqual(near["results"][0]["name"], "Kırmızı Tantuni")
        self.assertAlmostEqual(near["results"][0]["distance_km"], 0.0, places=3)
