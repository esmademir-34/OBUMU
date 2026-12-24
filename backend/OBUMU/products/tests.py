from decimal import Decimal

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APITestCase

from restaurants.models import Restaurant

from .models import Category, MenuItem, Product


def make_restaurant(name, **extra):
    return Restaurant.objects.create(name=name, address=f"{name} adresi", **extra)


class MenuItemModelTests(TestCase):
    def setUp(self):
        self.restaurant = make_restaurant("R")
        self.product = Product.objects.create(
            category=Category.objects.create(name="Döner"), name="Tavuk Döner"
        )

    def test_display_name_falls_back_to_product(self):
        item = MenuItem.objects.create(
            restaurant=self.restaurant, product=self.product, price=Decimal("100")
        )
        self.assertEqual(item.display_name, "Tavuk Döner")

        item.name = "Dürüm Tavuk Döner"
        self.assertEqual(item.display_name, "Dürüm Tavuk Döner")

    def test_price_must_be_positive(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            MenuItem.objects.create(
                restaurant=self.restaurant, product=self.product, price=Decimal("0")
            )

    def test_grams_must_be_positive_when_given(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            MenuItem.objects.create(
                restaurant=self.restaurant, product=self.product,
                price=Decimal("10"), grams=0,
            )


class ProductApiTestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("u", "u@example.com", "x")
        self.client.force_authenticate(self.user)

        self.doner = Category.objects.create(name="Döner")
        self.corba = Category.objects.create(name="Çorba")
        self.tavuk = Product.objects.create(category=self.doner, name="Tavuk Döner")
        self.et = Product.objects.create(category=self.doner, name="Et Döner")
        self.mercimek = Product.objects.create(category=self.corba, name="Mercimek Çorbası")

        self.a = make_restaurant("A Döner", average_rating=Decimal("4.50"))
        self.b = make_restaurant("B Döner", average_rating=Decimal("3.00"))
        self.c = make_restaurant("C Döner", average_rating=Decimal("5.00"))

        self.a_tavuk = MenuItem.objects.create(
            restaurant=self.a, product=self.tavuk, price=Decimal("120"), grams=150
        )
        self.b_tavuk = MenuItem.objects.create(
            restaurant=self.b, product=self.tavuk, price=Decimal("90"), grams=100
        )
        self.c_tavuk = MenuItem.objects.create(
            restaurant=self.c, product=self.tavuk, price=Decimal("100")  # gramaj yok
        )
        MenuItem.objects.create(
            restaurant=self.a, product=self.et, price=Decimal("180"), grams=150
        )
        MenuItem.objects.create(
            restaurant=self.a, product=self.mercimek, price=Decimal("60")
        )


class AccessTests(ProductApiTestCase):
    def test_all_product_endpoints_are_public(self):
        # Ekip kararı (22.12.2026): menü ve fiyatlar girişsiz okunur.
        self.client.force_authenticate(None)

        for url in (
            "/api/products/",
            "/api/products/categories/",
            f"/api/products/{self.tavuk.pk}/compare/",
            f"/api/restaurants/{self.a.pk}/menu/",
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)


class CatalogTests(ProductApiTestCase):
    def test_categories_list_their_variants(self):
        body = self.client.get("/api/products/categories/").json()

        doner = next(c for c in body if c["name"] == "Döner")
        self.assertEqual(
            [p["name"] for p in doner["products"]], ["Et Döner", "Tavuk Döner"]
        )

    def test_product_search_ignores_turkish_characters(self):
        body = self.client.get("/api/products/", {"search": "corba"}).json()
        self.assertEqual([p["name"] for p in body], ["Mercimek Çorbası"])

    def test_product_filter_by_category(self):
        body = self.client.get("/api/products/", {"category": self.doner.pk}).json()
        self.assertEqual({p["name"] for p in body}, {"Tavuk Döner", "Et Döner"})

    def test_invalid_category_is_400(self):
        self.assertEqual(
            self.client.get("/api/products/", {"category": "abc"}).status_code, 400
        )


class CompareTests(ProductApiTestCase):
    def url(self, product=None):
        return f"/api/products/{(product or self.tavuk).pk}/compare/"

    def test_default_is_cheapest_first_and_includes_no_grams(self):
        body = self.client.get(self.url()).json()

        self.assertEqual(body["product"]["name"], "Tavuk Döner")
        self.assertEqual(body["count"], 3)
        self.assertEqual(
            [r["restaurant"]["name"] for r in body["results"]],
            ["B Döner", "C Döner", "A Döner"],
        )

        first = body["results"][0]
        self.assertEqual(first["price"], 90.0)
        self.assertEqual(first["grams"], 100)
        self.assertEqual(first["grams_display"], "100 g")
        self.assertEqual(first["restaurant"]["average_rating"], 3.0)

        no_grams = body["results"][1]
        self.assertIsNone(no_grams["grams"])
        self.assertEqual(no_grams["grams_display"], "Gramaj belirtilmemiş")

    def test_min_grams_drops_lower_and_unspecified(self):
        body = self.client.get(self.url(), {"min_grams": 120}).json()

        self.assertEqual(
            [r["restaurant"]["name"] for r in body["results"]], ["A Döner"]
        )

    def test_ordering_by_rating_desc(self):
        body = self.client.get(self.url(), {"ordering": "-rating"}).json()

        self.assertEqual(
            [r["restaurant"]["name"] for r in body["results"]],
            ["C Döner", "A Döner", "B Döner"],
        )

    def test_ordering_by_grams_puts_unspecified_last(self):
        for ordering, expected in (
            ("grams", ["B Döner", "A Döner", "C Döner"]),
            ("-grams", ["A Döner", "B Döner", "C Döner"]),
        ):
            with self.subTest(ordering=ordering):
                body = self.client.get(self.url(), {"ordering": ordering}).json()
                self.assertEqual(
                    [r["restaurant"]["name"] for r in body["results"]], expected
                )

    def test_hides_inactive_restaurants_and_unavailable_items(self):
        self.b.is_active = False
        self.b.save()
        self.c_tavuk.is_available = False
        self.c_tavuk.save()

        body = self.client.get(self.url()).json()

        self.assertEqual(
            [r["restaurant"]["name"] for r in body["results"]], ["A Döner"]
        )

    def test_variants_are_compared_separately(self):
        body = self.client.get(self.url(self.et)).json()

        self.assertEqual(body["count"], 1)
        self.assertEqual(body["results"][0]["price"], 180.0)

    def test_invalid_params_are_400(self):
        for params in ({"min_grams": "0"}, {"min_grams": "x"}, {"ordering": "name"}):
            with self.subTest(params=params):
                self.assertEqual(self.client.get(self.url(), params).status_code, 400)

    def test_unknown_product_is_404(self):
        self.assertEqual(
            self.client.get("/api/products/9999/compare/").status_code, 404
        )


class RestaurantMenuTests(ProductApiTestCase):
    def test_menu_lists_restaurant_items_grouped_by_category(self):
        body = self.client.get(f"/api/restaurants/{self.a.pk}/menu/").json()

        self.assertEqual(
            [i["name"] for i in body],
            ["Mercimek Çorbası", "Et Döner", "Tavuk Döner"],
        )
        self.assertEqual(body[0]["product"]["category"], "Çorba")
        self.assertEqual(body[0]["grams_display"], "Gramaj belirtilmemiş")

    def test_drinks_come_last(self):
        for category, product in (("İçecek", "Ayran"), ("Kahve", "Latte"),
                                  ("Kahvaltı", "Menemen"), ("Tatlı", "Künefe")):
            MenuItem.objects.create(
                restaurant=self.a, price=Decimal("50"),
                product=Product.objects.create(
                    category=Category.objects.create(name=category), name=product),
            )

        body = self.client.get(f"/api/restaurants/{self.a.pk}/menu/").json()
        categories = list(dict.fromkeys(i["product"]["category"] for i in body))
        self.assertEqual(
            categories, ["Çorba", "Döner", "Kahvaltı", "Tatlı", "Kahve", "İçecek"])

    def test_menu_filters(self):
        url = f"/api/restaurants/{self.a.pk}/menu/"

        by_category = self.client.get(url, {"category": self.corba.pk}).json()
        self.assertEqual([i["name"] for i in by_category], ["Mercimek Çorbası"])

        by_grams = self.client.get(url, {"min_grams": 150}).json()
        self.assertEqual(
            [i["name"] for i in by_grams], ["Et Döner", "Tavuk Döner"]
        )

    def test_inactive_or_unknown_restaurant_is_404(self):
        self.a.is_active = False
        self.a.save()

        self.assertEqual(
            self.client.get(f"/api/restaurants/{self.a.pk}/menu/").status_code, 404
        )
        self.assertEqual(
            self.client.get("/api/restaurants/9999/menu/").status_code, 404
        )


class InMenuFilterTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(User.objects.create_user("u", "u@example.com", "x"))
        food = Category.objects.create(name="Döner")
        snack = Category.objects.create(name="Atıştırmalık")
        self.sold = Product.objects.create(category=food, name="Tavuk Döner")
        self.unavailable = Product.objects.create(category=food, name="Et Döner")
        self.passive_only = Product.objects.create(category=food, name="İskender")
        self.never = Product.objects.create(category=snack, name="Cheetos")
        active = Restaurant.objects.create(name="Açık", address="a")
        passive = Restaurant.objects.create(name="Pasif", address="a", is_active=False)
        MenuItem.objects.create(restaurant=active, product=self.sold, price=Decimal("100"))
        MenuItem.objects.create(restaurant=active, product=self.unavailable,
                                price=Decimal("120"), is_available=False)
        MenuItem.objects.create(restaurant=passive, product=self.passive_only, price=Decimal("90"))

    def test_categories(self):
        everything = self.client.get("/api/products/categories/").json()
        self.assertEqual(sum(len(c["products"]) for c in everything), 4)

        only = self.client.get("/api/products/categories/?in_menu=1").json()
        self.assertEqual([c["name"] for c in only], ["Döner"])  # çeşitsiz tür gizlenir
        self.assertEqual([p["name"] for p in only[0]["products"]], ["Tavuk Döner"])

    def test_product_search(self):
        names = [p["name"] for p in
                 self.client.get("/api/products/?search=doner&in_menu=true").json()]
        self.assertEqual(names, ["Tavuk Döner"])
        self.assertEqual(len(self.client.get("/api/products/?in_menu=0").json()), 4)
