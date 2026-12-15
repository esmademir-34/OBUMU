from decimal import Decimal
from unittest import mock

from django.contrib.auth.models import User
from django.core.cache import cache
from rest_framework.test import APITestCase
from rest_framework.throttling import ScopedRateThrottle

from products.models import Category, MenuItem, Product
from restaurants.models import Restaurant

from .models import RestaurantClick, SiteVisit


class StatsTests(APITestCase):
    def setUp(self):
        cache.clear()  # oran sınırı sayaçları testler arasında taşınmasın
        self.user = User.objects.create_user("u", "u@example.com", "x")
        self.a = Restaurant.objects.create(name="A", address="adres")
        self.b = Restaurant.objects.create(name="B", address="adres")

    # --- kayıt -----------------------------------------------------------
    def test_click_is_public_and_counted(self):
        response = self.client.post(f"/api/restaurants/{self.a.pk}/click/")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json(), {"restaurant": self.a.pk, "click_count": 1})

        self.client.force_authenticate(self.user)
        self.client.post(f"/api/restaurants/{self.a.pk}/click/")
        self.assertEqual(RestaurantClick.objects.filter(user=self.user).count(), 1)

    def test_click_on_inactive_or_unknown_restaurant_is_404(self):
        self.a.is_active = False
        self.a.save()
        self.assertEqual(
            self.client.post(f"/api/restaurants/{self.a.pk}/click/").status_code, 404
        )
        self.assertEqual(self.client.post("/api/restaurants/9999/click/").status_code, 404)

    def test_visit_with_visitor_id_counts_once_per_day(self):
        first = self.client.post("/api/stats/visit/", {"visitor_id": "abc12345-x"})
        again = self.client.post("/api/stats/visit/", {"visitor_id": "abc12345-x"})
        other = self.client.post("/api/stats/visit/", {"visitor_id": "zzz99999"})

        self.assertEqual((first.status_code, first.json()), (201, {"counted": True}))
        self.assertEqual((again.status_code, again.json()), (200, {"counted": False}))
        self.assertEqual(other.status_code, 201)
        self.assertEqual(SiteVisit.objects.count(), 2)

    def test_visit_without_visitor_id_always_counts(self):
        self.client.post("/api/stats/visit/")
        self.client.post("/api/stats/visit/")
        self.assertEqual(SiteVisit.objects.count(), 2)

    def test_invalid_visitor_id(self):
        for bad in ("kisa", "x" * 65, "boşluk var", "<script>"):
            with self.subTest(visitor_id=bad):
                response = self.client.post("/api/stats/visit/", {"visitor_id": bad})
                self.assertEqual(response.status_code, 400)

    def test_tracking_is_rate_limited(self):
        with mock.patch.object(
            ScopedRateThrottle, "THROTTLE_RATES", {"tracking": "2/min"}
        ):
            codes = [self.client.post("/api/stats/visit/").status_code
                     for _ in range(3)]

        self.assertEqual(codes, [201, 201, 429])

    # --- görüntüleme -----------------------------------------------------
    def test_summary_is_public_but_per_restaurant_needs_login(self):
        summary = self.client.get("/api/stats/")
        self.assertEqual(summary.status_code, 200)
        self.assertEqual(set(summary.json()), {
            "total_site_visits", "total_restaurant_clicks",
            "total_registered_users", "sponsored_restaurants",
        })
        self.assertEqual(self.client.get("/api/stats/restaurants/").status_code, 401)

    def test_summary_uses_real_records(self):
        inactive = User.objects.create_user("pasif", "p@example.com", "x",
                                            is_active=False)
        self.assertIsNotNone(inactive)
        SiteVisit.objects.create(date="2026-12-15")
        RestaurantClick.objects.create(restaurant=self.a)
        RestaurantClick.objects.create(restaurant=self.a)
        RestaurantClick.objects.create(restaurant=self.b)
        self.client.force_authenticate(self.user)

        body = self.client.get("/api/stats/").json()

        self.assertEqual(body, {
            "total_site_visits": 1,
            "total_restaurant_clicks": 3,
            "total_registered_users": 2,  # pasif hesap da sayılır
            "sponsored_restaurants": 0,  # gerçek kayıtlardan; henüz sponsor yok
        })

    def test_per_restaurant_clicks(self):
        RestaurantClick.objects.create(restaurant=self.b)
        self.client.force_authenticate(self.user)

        body = self.client.get("/api/stats/restaurants/").json()

        self.assertEqual(body, [
            {"id": self.b.pk, "name": "B", "click_count": 1},
            {"id": self.a.pk, "name": "A", "click_count": 0},
        ])

    def test_click_count_on_restaurant_and_comparison(self):
        RestaurantClick.objects.create(restaurant=self.a)
        RestaurantClick.objects.create(restaurant=self.a)
        product = Product.objects.create(
            category=Category.objects.create(name="Döner"), name="Tavuk Döner"
        )
        MenuItem.objects.create(restaurant=self.a, product=product, price=Decimal("90"))
        self.client.force_authenticate(self.user)

        detail = self.client.get(f"/api/restaurants/{self.a.pk}/").json()
        self.assertEqual(detail["click_count"], 2)

        compare = self.client.get(f"/api/products/{product.pk}/compare/").json()
        self.assertEqual(compare["results"][0]["restaurant"]["click_count"], 2)
