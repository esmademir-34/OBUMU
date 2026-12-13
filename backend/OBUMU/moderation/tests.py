from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from audit.models import AuditLog
from restaurants.models import Restaurant
from reviews.models import Review

from .checks import comment_problem, find_banned_word
from .models import BannedWord, ReviewReport
from .services import keep_review, remove_review, restore_review

SCORES = {"score_overall": 5, "score_taste": 5, "score_value": 5,
          "score_service": 5, "score_cleanliness": 5}


def make_user(name, **extra):
    return User.objects.create_user(name, f"{name}@example.com", "Parola-123", **extra)


def make_review(user, restaurant, comment="Güzel yer", score=5):
    return Review.objects.create(
        user=user, restaurant=restaurant, comment=comment,
        **{k: score for k in SCORES},
    )


class CheckTests(TestCase):
    def setUp(self):
        BannedWord.objects.create(word="salak")
        BannedWord.objects.create(word="Çok Kötü Söz")

    def test_banned_word_turkish_and_case_insensitive_with_suffix(self):
        for text in ("Garson SALAK", "salaklık yaptılar", "şalak değil ama SAlAk",
                     "cok kotu soz söyledi", "ÇOK KÖTÜ SÖZ"):
            with self.subTest(text=text):
                self.assertIsNotNone(find_banned_word(text))

    def test_word_inside_another_word_is_not_matched(self):
        self.assertIsNone(find_banned_word("Masalaktan hoşlandık"))
        self.assertIsNone(find_banned_word("Yemekler soğuktu, servis yavaştı."))

    def test_negative_review_is_allowed(self):
        self.assertIsNone(comment_problem(
            "Berbattı, bir daha gelmem. Fiyatlar çok pahalı, temizlik kötü."))

    def test_links_are_spam(self):
        for text in ("Bakın http://x.co", "www.indirim.com adresine gelin",
                     "ucuzburger.com.tr de daha iyi"):
            with self.subTest(text=text):
                self.assertIsNotNone(comment_problem(text))
        self.assertIsNone(comment_problem("Saat 12.30 gibi gittik, porsiyon 1.5 kişilik"))


class ReviewWriteCheckTests(APITestCase):
    def setUp(self):
        self.user = make_user("u")
        self.restaurant = Restaurant.objects.create(name="R", address="a")
        self.url = f"/api/restaurants/{self.restaurant.pk}/reviews/"
        self.client.force_authenticate(self.user)
        BannedWord.objects.create(word="salak")

    def test_banned_word_rejected_on_create_and_edit(self):
        bad = self.client.post(self.url, {"comment": "Garson salak", **SCORES})
        self.assertEqual(bad.status_code, 400)
        self.assertIn("comment", bad.json())
        self.assertFalse(Review.objects.exists())

        review_id = self.client.post(self.url, {"comment": "İyiydi", **SCORES}).json()["id"]
        edit = self.client.patch(f"/api/reviews/{review_id}/", {"comment": "salaklar"})
        self.assertEqual(edit.status_code, 400)
        self.assertEqual(Review.objects.get().comment, "İyiydi")

    def test_duplicate_within_a_day_rejected_but_edit_of_same_is_ok(self):
        first = self.client.post(self.url, {"comment": "Lahmacun harika", **SCORES})
        self.assertEqual(first.status_code, 201)
        again = self.client.post(self.url, {"comment": "lahmacun HARİKA!", **SCORES})
        self.assertEqual(again.status_code, 400)

        # Kendi yorumunu aynı metinle düzenlemek spam sayılmaz.
        edit = self.client.patch(f"/api/reviews/{first.json()['id']}/",
                                 {"comment": "Lahmacun harika", "score_taste": 4})
        self.assertEqual(edit.status_code, 200)

        # 24 saat sonra aynı metin yeniden yazılabilir (farklı deneyim).
        Review.objects.update(created_at=timezone.now() - timedelta(hours=25))
        self.assertEqual(
            self.client.post(self.url, {"comment": "Lahmacun harika", **SCORES}).status_code,
            201,
        )


class ReportTests(APITestCase):
    def setUp(self):
        self.author = make_user("yazan")
        self.reporter = make_user("sikayetci")
        self.restaurant = Restaurant.objects.create(name="R", address="a")
        self.review = make_review(self.author, self.restaurant)
        self.url = f"/api/reviews/{self.review.pk}/report/"
        self.client.force_authenticate(self.reporter)

    def test_reasons_list(self):
        keys = [r["key"] for r in self.client.get("/api/reviews/report-reasons/").json()]
        self.assertEqual(keys, ["insult", "threat", "spam", "misleading",
                                "personal_info", "other"])

    def test_report_once(self):
        response = self.client.post(self.url, {"reason": "insult"})
        self.assertEqual(response.status_code, 201, response.json())
        self.assertEqual(response.json()["status"], "pending")
        self.assertEqual(self.client.post(self.url, {"reason": "spam"}).status_code, 400)
        self.assertEqual(ReviewReport.objects.count(), 1)

    def test_validation(self):
        self.assertEqual(self.client.post(self.url, {"reason": "yok"}).status_code, 400)
        other = self.client.post(self.url, {"reason": "other"})
        self.assertIn("note", other.json())
        self.assertEqual(
            self.client.post(self.url, {"reason": "other", "note": "Rakip işletme"})
            .status_code, 201)

    def test_cannot_report_own_or_requires_login(self):
        self.client.force_authenticate(self.author)
        self.assertEqual(self.client.post(self.url, {"reason": "spam"}).status_code, 400)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(self.url, {"reason": "spam"}).status_code, 401)


class ModerationServiceTests(APITestCase):
    def setUp(self):
        self.admin = make_user("yonetici", is_staff=True, is_superuser=True)
        self.author = make_user("yazan")
        self.reporter = make_user("sikayetci")
        self.restaurant = Restaurant.objects.create(name="R", address="a")
        self.good = make_review(self.author, self.restaurant, "İyi", score=5)
        self.bad = make_review(self.reporter, self.restaurant, "Kötü", score=1)
        ReviewReport.objects.create(review=self.bad, reporter=self.author, reason="insult")

    def test_remove_hides_review_and_recalculates_rating(self):
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.total_reviews, 2)

        remove_review(self.bad, self.admin)

        self.bad.refresh_from_db()
        self.assertTrue(self.bad.is_removed)
        self.assertTrue(Review.objects.filter(pk=self.bad.pk).exists())  # silinmedi
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.total_reviews, 1)
        self.assertEqual(self.restaurant.average_rating, Decimal("5.00"))
        self.assertEqual(ReviewReport.objects.get().status, "removed")
        self.assertTrue(AuditLog.objects.filter(action="update").exists())

        self.client.force_authenticate(self.author)
        listed = self.client.get(f"/api/restaurants/{self.restaurant.pk}/reviews/").json()
        self.assertEqual([r["id"] for r in listed["results"]], [self.good.pk])
        self.assertEqual(self.client.get(f"/api/reviews/{self.bad.pk}/").status_code, 404)
        profile = self.client.get("/api/users/profiles/sikayetci/").json()
        self.assertEqual(profile["total_reviews"], 0)
        ratings = self.client.get(f"/api/restaurants/{self.restaurant.pk}/ratings/").json()
        self.assertEqual(ratings["categories"][0]["average"], 5.0)

        restore_review(self.bad, self.admin)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.total_reviews, 2)

    def test_keep_closes_reports_without_touching_review(self):
        keep_review(self.bad, self.admin)
        self.bad.refresh_from_db()
        self.assertFalse(self.bad.is_removed)
        report = ReviewReport.objects.get()
        self.assertEqual((report.status, report.reviewed_by), ("kept", self.admin))

    def test_admin_actions(self):
        self.client.force_login(self.admin)
        report = ReviewReport.objects.get()
        url = reverse("admin:moderation_reviewreport_changelist")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get(
            reverse("admin:moderation_reviewreport_change", args=[report.pk])
        ).status_code, 200)

        self.client.post(url, {"action": "remove", "_selected_action": [report.pk]})
        self.bad.refresh_from_db()
        self.assertTrue(self.bad.is_removed)

    def test_banned_words_managed_in_admin_and_logged(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("admin:moderation_bannedword_add"), {"word": "yeni"})
        self.assertTrue(BannedWord.objects.filter(word="yeni").exists())
        self.assertTrue(AuditLog.objects.filter(action="create",
                                                target_repr="yeni").exists())

    def test_no_ban_for_user(self):
        remove_review(self.bad, self.admin)
        self.client.force_authenticate(self.reporter)
        response = self.client.post(
            f"/api/restaurants/{self.restaurant.pk}/reviews/",
            {"comment": "Yeni deneyimim", **SCORES},
        )
        self.assertEqual(response.status_code, 201)


