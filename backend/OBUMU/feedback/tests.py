from django.contrib.auth.models import User
from django.core.cache import cache
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from audit.models import AuditLog

from .models import Feedback

URL = "/api/feedback/"
VALID = {
    "category": "bug",
    "message": "Menü sayfası açılmıyor, boş kalıyor.",
    "email": "misafir@example.com",
    "page_url": "/restoran/5",
}


class FeedbackApiTests(APITestCase):
    def setUp(self):
        cache.clear()  # oran sınırı sayaçları testler arasında taşınmasın

    def test_guest_can_send(self):
        response = self.client.post(URL, VALID, format="json")

        self.assertEqual(response.status_code, 201)
        fb = Feedback.objects.get()
        self.assertEqual((fb.category, fb.status, fb.user), ("bug", "new", None))
        self.assertEqual(fb.page_url, "/restoran/5")
        self.assertEqual(response.json()["id"], fb.pk)

    def test_token_links_user(self):
        user = User.objects.create_user("u", "u@example.com", "x")
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

        response = self.client.post(URL, {"category": "suggestion",
                                          "message": "Gece açık yerler filtresi olsun."})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Feedback.objects.get().user, user)

    def test_only_category_and_message_required(self):
        response = self.client.post(URL, {"category": "other", "message": "x" * 10})
        self.assertEqual(response.status_code, 201)

    def test_validation_messages_are_turkish_per_field(self):
        cases = [
            ({}, {"category": ["Kategori seçin."], "message": ["Mesaj yazın."]}),
            ({**VALID, "message": "kısa"}, {"message": ["Mesaj en az 10 karakter olmalı."]}),
            ({**VALID, "message": "  dokuz    "},
             {"message": ["Mesaj en az 10 karakter olmalı."]}),
            ({**VALID, "category": "spam"},
             {"category": ["Kategori bug, suggestion, complaint ya da other olmalı."]}),
            ({**VALID, "email": "olmaz"}, {"email": ["Geçerli bir e-posta adresi girin."]}),
        ]
        for data, errors in cases:
            with self.subTest(data=data):
                response = self.client.post(URL, data, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json(), errors)
        self.assertFalse(Feedback.objects.exists())

    def test_status_cannot_be_set_by_sender(self):
        self.client.post(URL, {**VALID, "status": "resolved", "user": 1}, format="json")
        fb = Feedback.objects.get()
        self.assertEqual((fb.status, fb.user), ("new", None))

    def test_throttled_after_limit(self):
        codes = [self.client.post(URL, VALID, format="json").status_code for _ in range(6)]
        self.assertEqual(codes, [201] * 5 + [429])

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(URL).status_code, 405)


class FeedbackAdminTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("yonetici", "y@example.com", "x")
        self.client.force_login(self.admin)
        self.fb = Feedback.objects.create(category="bug", message="Bir şey bozuk burada.",
                                          page_url="/ara")

    def test_list_and_mark_resolved(self):
        listing = self.client.get("/admin/feedback/feedback/")
        self.assertEqual(listing.status_code, 200)
        self.assertContains(listing, "/ara")

        self.client.post("/admin/feedback/feedback/", {
            "action": "mark_resolved", "_selected_action": [self.fb.pk],
        })
        self.fb.refresh_from_db()
        self.assertEqual(self.fb.status, "resolved")
        self.assertTrue(AuditLog.objects.exists())

    def test_cannot_add_from_admin(self):
        self.assertEqual(self.client.get("/admin/feedback/feedback/add/").status_code, 403)
