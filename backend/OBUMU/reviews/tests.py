import shutil
import tempfile
from decimal import Decimal
from io import BytesIO
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APITestCase

from restaurants.models import Restaurant

from .models import Review, ReviewPhoto

TEMP_MEDIA = tempfile.mkdtemp(prefix="obumu-test-media-")


def tearDownModule():
    shutil.rmtree(TEMP_MEDIA, ignore_errors=True)


def image_file(name="foto.png"):
    buffer = BytesIO()
    Image.new("RGB", (4, 4), "red").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


def scores(overall=5, taste=4, value=3, service=4, cleanliness=5):
    return {
        "score_overall": overall,
        "score_taste": taste,
        "score_value": value,
        "score_service": service,
        "score_cleanliness": cleanliness,
    }


def make_review(user, restaurant, comment="Güzeldi", **score_overrides):
    return Review.objects.create(
        user=user, restaurant=restaurant, comment=comment, **scores(**score_overrides)
    )


class ReviewModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("u", "u@example.com", "x")
        self.restaurant = Restaurant.objects.create(name="R", address="adres")

    def test_average_score_of_five_categories(self):
        review = make_review(self.user, self.restaurant)  # 5+4+3+4+5 = 21
        self.assertEqual(review.average_score, Decimal("4.20"))

    def test_scores_must_be_between_1_and_5(self):
        for bad in (0, 6):
            with self.subTest(score=bad), self.assertRaises(IntegrityError), \
                    transaction.atomic():
                make_review(self.user, self.restaurant, taste=bad)

    def test_restaurant_rating_follows_reviews(self):
        other = User.objects.create_user("o", "o@example.com", "x")
        first = make_review(self.user, self.restaurant)  # 4.20
        make_review(other, self.restaurant, **dict(
            overall=1, taste=1, value=1, service=1, cleanliness=1))  # 1.00

        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.total_reviews, 2)
        self.assertEqual(self.restaurant.average_rating, Decimal("2.60"))

        first.delete()
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.total_reviews, 1)
        self.assertEqual(self.restaurant.average_rating, Decimal("1.00"))

        Review.objects.all().delete()
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.total_reviews, 0)
        self.assertEqual(self.restaurant.average_rating, Decimal("0"))


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class ReviewApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "ayse", "ayse@example.com", "x", first_name="Ayşe"
        )
        self.other = User.objects.create_user("ali", "ali@example.com", "x")
        self.restaurant = Restaurant.objects.create(name="Tantuni", address="adres")
        self.client.force_authenticate(self.user)
        self.list_url = f"/api/restaurants/{self.restaurant.pk}/reviews/"

    def detail_url(self, review):
        return f"/api/reviews/{review.pk}/"

    # --- erişim ----------------------------------------------------------
    def test_reading_is_public_writing_needs_login(self):
        self.other.last_name = "Yılmaz"
        self.other.save()
        review = make_review(self.other, self.restaurant)
        self.client.force_authenticate(None)

        for url in (
            self.list_url,
            self.detail_url(review),
            f"/api/restaurants/{self.restaurant.pk}/ratings/",
        ):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

        # Girişsiz ziyaretçi soyadının yalnızca baş harfini görür.
        author = self.client.get(self.list_url).json()["results"][0]["user"]
        self.assertEqual(author["last_name"], "Y.")
        self.assertFalse(self.client.get(self.list_url).json()["results"][0]["is_mine"])

        self.assertEqual(self.client.post(self.list_url, {"comment": "x", **scores()},
                                          format="json").status_code, 401)
        self.assertEqual(self.client.patch(self.detail_url(review), {"comment": "y"},
                                           format="json").status_code, 401)
        self.assertEqual(self.client.delete(self.detail_url(review)).status_code, 401)

        self.client.force_authenticate(self.user)
        author = self.client.get(self.list_url).json()["results"][0]["user"]
        self.assertEqual(author["last_name"], "Yılmaz")

    # --- yazma -----------------------------------------------------------
    def test_create_review_with_json(self):
        response = self.client.post(
            self.list_url, {"comment": "  Çok iyi  ", **scores()}, format="json"
        )

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(body["comment"], "Çok iyi")
        self.assertEqual(body["average_score"], 4.2)
        self.assertEqual(body["user"]["username"], "ayse")
        self.assertNotIn("email", body["user"])
        self.assertTrue(body["is_mine"])
        self.assertEqual(body["photos"], [])

        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.total_reviews, 1)
        self.assertEqual(self.restaurant.average_rating, Decimal("4.20"))

    def test_create_review_with_photos(self):
        response = self.client.post(
            self.list_url,
            {"comment": "Fotoğraflı", **scores(),
             "photos": [image_file("a.png"), image_file("b.png")]},
            format="multipart",
        )

        self.assertEqual(response.status_code, 201, response.content)
        photos = response.json()["photos"]
        self.assertEqual(len(photos), 2)
        self.assertTrue(photos[0]["image"].startswith("http://testserver/media/"))

    def test_more_than_five_photos_is_rejected(self):
        response = self.client.post(
            self.list_url,
            {"comment": "Çok foto", **scores(),
             "photos": [image_file(f"{i}.png") for i in range(6)]},
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("photos", response.json())
        self.assertEqual(Review.objects.count(), 0)

    def test_non_image_file_is_rejected(self):
        fake = SimpleUploadedFile("x.png", b"resim degil", content_type="image/png")
        response = self.client.post(
            self.list_url, {"comment": "x", **scores(), "photos": [fake]},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)

    def test_validation_errors(self):
        cases = (
            {"comment": "   ", **scores()},
            {"comment": "x", **scores(taste=6)},
            {"comment": "x", **scores(overall=0)},
            {"comment": "x", "score_overall": 5},  # eksik kategoriler
        )
        for data in cases:
            with self.subTest(data=data):
                response = self.client.post(self.list_url, data, format="json")
                self.assertEqual(response.status_code, 400)

    def test_same_user_can_review_same_restaurant_again(self):
        for comment in ("İlk ziyaret", "İkinci ziyaret"):
            response = self.client.post(
                self.list_url, {"comment": comment, **scores()}, format="json"
            )
            self.assertEqual(response.status_code, 201)

        self.assertEqual(Review.objects.filter(user=self.user).count(), 2)

    def test_inactive_restaurant_is_404(self):
        self.restaurant.is_active = False
        self.restaurant.save()

        self.assertEqual(self.client.get(self.list_url).status_code, 404)
        response = self.client.post(
            self.list_url, {"comment": "x", **scores()}, format="json"
        )
        self.assertEqual(response.status_code, 404)

    # --- okuma -----------------------------------------------------------
    def test_list_is_newest_first_and_paginated(self):
        old = make_review(self.other, self.restaurant, comment="eski")
        new = make_review(self.user, self.restaurant, comment="yeni")

        body = self.client.get(self.list_url).json()

        self.assertEqual(body["count"], 2)
        self.assertEqual([r["id"] for r in body["results"]], [new.pk, old.pk])
        self.assertEqual([r["is_mine"] for r in body["results"]], [True, False])

    def test_rating_summary(self):
        make_review(self.user, self.restaurant)
        make_review(self.other, self.restaurant, taste=2)

        body = self.client.get(f"/api/restaurants/{self.restaurant.pk}/ratings/").json()

        self.assertEqual(body["total_reviews"], 2)
        self.assertEqual(body["average_rating"], 4.0)  # (4.20 + 3.80) / 2
        taste = next(c for c in body["categories"] if c["key"] == "score_taste")
        self.assertEqual(taste, {"key": "score_taste", "label": "Yemek lezzeti",
                                 "average": 3.0})

    def test_rating_summary_without_reviews(self):
        body = self.client.get(f"/api/restaurants/{self.restaurant.pk}/ratings/").json()

        self.assertEqual(body["total_reviews"], 0)
        self.assertTrue(all(c["average"] is None for c in body["categories"]))

    # --- düzenleme / silme -----------------------------------------------
    def test_owner_can_edit_review_and_rating_updates(self):
        review = make_review(self.user, self.restaurant)

        response = self.client.patch(
            self.detail_url(review), {"comment": "Fikrim değişti",
                                      **scores(1, 1, 1, 1, 1)}, format="json"
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["comment"], "Fikrim değişti")
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.average_rating, Decimal("1.00"))

    def test_owner_can_replace_photos(self):
        review = make_review(self.user, self.restaurant)
        keep = ReviewPhoto.objects.create(review=review, image=image_file("keep.png"))
        drop = ReviewPhoto.objects.create(review=review, image=image_file("drop.png"))
        drop_path = Path(drop.image.path)
        self.assertTrue(drop_path.exists())

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch(
                self.detail_url(review),
                {"remove_photo_ids": [drop.pk], "photos": [image_file("new.png")]},
                format="multipart",
            )

        self.assertEqual(response.status_code, 200, response.content)
        ids = [p["id"] for p in response.json()["photos"]]
        self.assertEqual(len(ids), 2)
        self.assertIn(keep.pk, ids)
        self.assertNotIn(drop.pk, ids)
        self.assertFalse(drop_path.exists())  # dosya da silindi

    def test_edit_cannot_exceed_five_photos(self):
        review = make_review(self.user, self.restaurant)
        for i in range(5):
            ReviewPhoto.objects.create(review=review, image=image_file(f"{i}.png"))

        response = self.client.patch(
            self.detail_url(review), {"photos": [image_file("6.png")]},
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(review.photos.count(), 5)

    def test_cannot_remove_photo_of_another_review(self):
        mine = make_review(self.user, self.restaurant)
        theirs = make_review(self.other, self.restaurant)
        photo = ReviewPhoto.objects.create(review=theirs, image=image_file())

        response = self.client.patch(
            self.detail_url(mine), {"remove_photo_ids": [photo.pk]}, format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertTrue(ReviewPhoto.objects.filter(pk=photo.pk).exists())

    def test_others_cannot_edit_or_delete(self):
        review = make_review(self.other, self.restaurant)

        self.assertEqual(
            self.client.patch(self.detail_url(review), {"comment": "x"},
                              format="json").status_code,
            403,
        )
        self.assertEqual(self.client.delete(self.detail_url(review)).status_code, 403)
        self.assertTrue(Review.objects.filter(pk=review.pk).exists())

    def test_owner_can_delete_and_rating_updates(self):
        review = make_review(self.user, self.restaurant)

        self.assertEqual(self.client.delete(self.detail_url(review)).status_code, 204)

        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.total_reviews, 0)

    def test_put_is_not_allowed(self):
        review = make_review(self.user, self.restaurant)
        response = self.client.put(
            self.detail_url(review), {"comment": "x", **scores()}, format="json"
        )
        self.assertEqual(response.status_code, 405)

    def test_user_and_restaurant_cannot_be_changed(self):
        review = make_review(self.user, self.restaurant)
        other_restaurant = Restaurant.objects.create(name="Başka", address="adres")

        self.client.patch(
            self.detail_url(review),
            {"user": self.other.pk, "restaurant": other_restaurant.pk},
            format="json",
        )

        review.refresh_from_db()
        self.assertEqual(review.user_id, self.user.pk)
        self.assertEqual(review.restaurant_id, self.restaurant.pk)
