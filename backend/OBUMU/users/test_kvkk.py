import os
from decimal import Decimal
from unittest import mock

from django.contrib.auth.models import User
from django.test import override_settings

from business.models import BusinessApplication, RestaurantManager
from favorites.models import Favorite
from feedback.models import Feedback
from restaurants.models import Restaurant
from reviews.models import Review, ReviewPhoto
from stats.models import RestaurantClick

from .models import LegalConsent, UserProfile
from .tests import STRONG_PASSWORD, UserModuleBase, make_image_file, register_payload

SCORES = {f"score_{n}": 4 for n in ("overall", "taste", "value", "service", "cleanliness")}


class TermsTests(UserModuleBase):
    @override_settings(LEGAL_TERMS_VERSION="")
    def test_no_version_means_not_required(self):
        response = self.client.post("/api/users/register/", register_payload())
        self.assertEqual(response.status_code, 201)
        self.assertFalse(LegalConsent.objects.exists())

    @override_settings(LEGAL_TERMS_VERSION="1")
    def test_register_requires_acceptance_and_records_it(self):
        refused = self.client.post("/api/users/register/", register_payload())
        self.assertEqual(refused.status_code, 400)
        self.assertIn("accept_terms", refused.json())
        self.assertFalse(User.objects.exists())

        ok = self.client.post("/api/users/register/", register_payload(accept_terms=True))
        self.assertEqual(ok.status_code, 201)
        consent = LegalConsent.objects.get()
        self.assertEqual((consent.user.username, consent.version), ("esma", "1"))

    def test_profile_shows_status_and_reaccept_on_new_version(self):
        user = self.create_user()
        self.auth(user)
        with override_settings(LEGAL_TERMS_VERSION="1"):
            LegalConsent.objects.create(user=user, version="1")
            terms = self.client.get("/api/users/profile/").json()["terms"]
            self.assertEqual(terms, {"current_version": "1", "accepted_version": "1",
                                     "needs_acceptance": False})

        with override_settings(LEGAL_TERMS_VERSION="2"):
            self.assertTrue(
                self.client.get("/api/users/profile/").json()["terms"]["needs_acceptance"])
            self.assertEqual(self.client.post("/api/users/accept-terms/", {}).status_code, 400)
            response = self.client.post("/api/users/accept-terms/", {"accept_terms": True})
            self.assertEqual(response.status_code, 200)
            self.assertFalse(response.json()["terms"]["needs_acceptance"])
            self.client.post("/api/users/accept-terms/", {"accept_terms": True})  # tekrar zararsız
        self.assertEqual(LegalConsent.objects.filter(user=user).count(), 2)

    @override_settings(LEGAL_TERMS_VERSION="")
    def test_accept_without_published_text(self):
        self.auth(self.create_user())
        self.assertEqual(
            self.client.post("/api/users/accept-terms/", {"accept_terms": True}).status_code, 400)


class AccountDataTests(UserModuleBase):
    def setUp(self):
        super().setUp()
        self.user = self.create_user()
        self.other = self.create_user("diger", "d@example.com", "05559998877")
        self.restaurant = Restaurant.objects.create(name="Lokanta", address="a")
        self.review = Review.objects.create(user=self.user, restaurant=self.restaurant,
                                            comment="Güzel yer.", **SCORES)
        Review.objects.create(user=self.other, restaurant=self.restaurant,
                              comment="Fena değil.", **{k: 2 for k in SCORES})
        Favorite.objects.create(user=self.user, restaurant=self.restaurant)
        RestaurantManager.objects.create(user=self.user, restaurant=self.restaurant)
        BusinessApplication.objects.create(
            applicant=self.user, restaurant_name="X", contact_first_name="E",
            contact_last_name="Y", phone="0555", email="e@example.com", address="a")
        self.feedback = Feedback.objects.create(user=self.user, category="bug",
                                                message="Bir şey bozuk.", email="e@example.com")
        RestaurantClick.objects.create(restaurant=self.restaurant, user=self.user)
        LegalConsent.objects.create(user=self.user, version="1")
        self.auth(self.user)

    def test_my_data_contains_everything(self):
        response = self.client.get("/api/users/my-data/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        data = response.json()
        self.assertEqual(data["account"]["email"], "esma@example.com")
        self.assertEqual(data["account"]["phone"], "05551112233")
        self.assertEqual([r["comment"] for r in data["reviews"]], ["Güzel yer."])
        self.assertEqual(len(data["favorites"]), 1)
        self.assertEqual(len(data["business_applications"]), 1)
        self.assertEqual(len(data["managed_restaurants"]), 1)
        self.assertEqual(data["feedback"][0]["message"], "Bir şey bozuk.")
        self.assertEqual(data["restaurant_clicks"], 1)
        self.assertEqual(data["consents"][0]["version"], "1")

    def test_my_data_requires_login(self):
        self.client.credentials()
        self.assertEqual(self.client.get("/api/users/my-data/").status_code, 401)

    def test_wrong_password_deletes_nothing(self):
        response = self.client.post("/api/users/delete-account/", {"password": "yanlis"})
        self.assertEqual((response.status_code, response.json()),
                         (400, {"password": ["Şifre hatalı."]}))
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_delete_account(self):
        profile = self.user.profile
        profile.profile_photo = make_image_file()
        profile.save()
        photo_path = profile.profile_photo.path
        ReviewPhoto.objects.create(review=self.review, image=make_image_file("y.png"))

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post("/api/users/delete-account/",
                                        {"password": STRONG_PASSWORD})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        self.assertFalse(UserProfile.objects.filter(phone="05551112233").exists())
        self.assertFalse(Review.objects.filter(user_id=self.user.pk).exists())
        self.assertFalse(ReviewPhoto.objects.exists())
        self.assertFalse(Favorite.objects.exists())
        self.assertFalse(BusinessApplication.objects.exists())
        self.assertFalse(RestaurantManager.objects.exists())
        self.assertFalse(LegalConsent.objects.exists())
        self.assertFalse(os.path.exists(photo_path))
        self.feedback.refresh_from_db()
        self.assertEqual((self.feedback.user, self.feedback.email), (None, ""))
        self.assertIsNone(RestaurantClick.objects.get().user)
        # restoran puanı yalnızca kalan yoruma göre
        self.restaurant.refresh_from_db()
        self.assertEqual((self.restaurant.total_reviews, self.restaurant.average_rating),
                         (1, Decimal("2.00")))
        # eski token artık çalışmaz
        self.assertEqual(self.client.get("/api/users/profile/").status_code, 401)

    def test_staff_cannot_delete_via_api(self):
        self.user.is_staff = True
        self.user.save()
        response = self.client.post("/api/users/delete-account/",
                                    {"password": STRONG_PASSWORD})
        self.assertEqual(response.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())


class ConsentAdminTests(UserModuleBase):
    def test_consents_are_read_only_in_admin(self):
        admin = User.objects.create_superuser("y", "y@example.com", "x")
        consent = LegalConsent.objects.create(user=admin, version="1")
        self.client.force_login(admin)
        self.assertEqual(self.client.get("/admin/users/legalconsent/").status_code, 200)
        self.assertEqual(self.client.get("/admin/users/legalconsent/add/").status_code, 403)
        self.client.post(f"/admin/users/legalconsent/{consent.pk}/change/", {"version": "9"})
        consent.refresh_from_db()
        self.assertEqual(consent.version, "1")
