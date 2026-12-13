from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APITestCase

from restaurants.models import Restaurant

from .models import Favorite


def make_restaurant(name, **extra):
    return Restaurant.objects.create(name=name, address=f"{name} adresi", **extra)


class FavoriteModelTests(TestCase):
    def test_same_restaurant_cannot_be_favorited_twice(self):
        user = User.objects.create_user("u", "u@example.com", "x")
        restaurant = make_restaurant("R")
        Favorite.objects.create(user=user, restaurant=restaurant)

        with self.assertRaises(IntegrityError), transaction.atomic():
            Favorite.objects.create(user=user, restaurant=restaurant)


class FavoriteApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("ayse", "ayse@example.com", "x")
        self.other = User.objects.create_user("ali", "ali@example.com", "x")
        self.a = make_restaurant("A")
        self.b = make_restaurant("B")
        self.client.force_authenticate(self.user)

    def fav_url(self, restaurant):
        return f"/api/restaurants/{restaurant.pk}/favorite/"

    def test_requires_login(self):
        self.client.force_authenticate(None)

        self.assertEqual(self.client.get("/api/favorites/").status_code, 401)
        self.assertEqual(self.client.put(self.fav_url(self.a)).status_code, 401)
        self.assertEqual(self.client.delete(self.fav_url(self.a)).status_code, 401)

    def test_add_is_idempotent(self):
        first = self.client.put(self.fav_url(self.a))
        second = self.client.put(self.fav_url(self.a))

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(
            first.json(), {"restaurant": self.a.pk, "is_favorite": True,
                           "favorites_count": 1}
        )
        self.assertEqual(Favorite.objects.count(), 1)

    def test_remove(self):
        Favorite.objects.create(user=self.user, restaurant=self.a)
        Favorite.objects.create(user=self.other, restaurant=self.a)

        response = self.client.delete(self.fav_url(self.a))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["is_favorite"], False)
        self.assertEqual(response.json()["favorites_count"], 1)  # ali'ninki kalır
        self.assertFalse(Favorite.objects.filter(user=self.user).exists())

        # Zaten favori değilken çıkarmak da hata vermez.
        self.assertEqual(self.client.delete(self.fav_url(self.a)).status_code, 200)

    def test_inactive_or_unknown_restaurant(self):
        self.a.is_active = False
        self.a.save()

        self.assertEqual(self.client.put(self.fav_url(self.a)).status_code, 404)
        self.assertEqual(
            self.client.put("/api/restaurants/9999/favorite/").status_code, 404
        )

    def test_my_list_shows_only_my_favorites_newest_first(self):
        Favorite.objects.create(user=self.user, restaurant=self.a)
        Favorite.objects.create(user=self.user, restaurant=self.b)
        Favorite.objects.create(user=self.other, restaurant=self.a)

        body = self.client.get("/api/favorites/").json()

        self.assertEqual(body["count"], 2)
        self.assertEqual([r["name"] for r in body["results"]], ["B", "A"])
        self.assertTrue(all(r["is_favorite"] for r in body["results"]))
        a = next(r for r in body["results"] if r["name"] == "A")
        self.assertEqual(a["favorites_count"], 2)

    def test_list_hides_inactive_restaurants(self):
        Favorite.objects.create(user=self.user, restaurant=self.a)
        self.a.is_active = False
        self.a.save()

        self.assertEqual(self.client.get("/api/favorites/").json()["count"], 0)

    def test_restaurant_list_shows_count_and_my_flag(self):
        Favorite.objects.create(user=self.user, restaurant=self.a)
        Favorite.objects.create(user=self.other, restaurant=self.a)
        Favorite.objects.create(user=self.other, restaurant=self.b)

        results = self.client.get("/api/restaurants/").json()["results"]
        by_name = {r["name"]: r for r in results}

        self.assertEqual(by_name["A"]["favorites_count"], 2)
        self.assertTrue(by_name["A"]["is_favorite"])
        self.assertEqual(by_name["B"]["favorites_count"], 1)
        self.assertFalse(by_name["B"]["is_favorite"])

        detail = self.client.get(f"/api/restaurants/{self.a.pk}/").json()
        self.assertEqual(detail["favorites_count"], 2)
        self.assertTrue(detail["is_favorite"])

    def test_anonymous_list_has_count_but_no_favorite_flag_true(self):
        Favorite.objects.create(user=self.user, restaurant=self.a)
        self.client.force_authenticate(None)

        a = next(
            r for r in self.client.get("/api/restaurants/").json()["results"]
            if r["name"] == "A"
        )
        self.assertEqual(a["favorites_count"], 1)
        self.assertFalse(a["is_favorite"])

    def test_nobody_can_see_whose_favorite_it_is(self):
        Favorite.objects.create(user=self.other, restaurant=self.a)

        detail = self.client.get(f"/api/restaurants/{self.a.pk}/").json()
        self.assertNotIn("ali", str(detail))

        # Başkasının listesine giden bir adres yok.
        self.assertEqual(
            self.client.get(f"/api/favorites/?user={self.other.pk}").json()["count"], 0
        )
