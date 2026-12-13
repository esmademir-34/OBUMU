from datetime import timedelta

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from audit.models import AuditLog
from business.models import RestaurantManager
from restaurants.models import Restaurant

from . import services
from .models import Campaign, SponsorApplication, Sponsorship


def make_user(name, **extra):
    return User.objects.create_user(name, f"{name}@example.com", "Parola-123", **extra)


class Base(APITestCase):
    def setUp(self):
        self.owner = make_user("sahip")
        self.stranger = make_user("yabanci")
        self.admin = make_user("yonetici", is_staff=True, is_superuser=True)
        self.restaurant = Restaurant.objects.create(name="Lokanta", address="a")
        self.other = Restaurant.objects.create(name="Başkası", address="a")
        RestaurantManager.objects.create(user=self.owner, restaurant=self.restaurant)
        self.client.force_authenticate(self.owner)
        self.now = timezone.now()

    def campaign(self, status="approved", start=-1, end=1, restaurant=None):
        return Campaign.objects.create(
            restaurant=restaurant or self.restaurant, title="İndirim",
            starts_at=self.now + timedelta(hours=start),
            ends_at=self.now + timedelta(hours=end), status=status,
        )


class CampaignTests(Base):
    def url(self, pk=None):
        return f"/api/business/restaurants/{pk or self.restaurant.pk}/campaigns/"

    def test_business_creates_pending_campaign(self):
        response = self.client.post(self.url(), {
            "title": "Öğle menüsü %20", "description": "Hafta içi",
            "starts_at": (self.now + timedelta(days=1)).isoformat(),
            "ends_at": (self.now + timedelta(days=5)).isoformat(),
            "status": "approved",  # yok sayılır
        }, format="json")

        self.assertEqual(response.status_code, 201, response.json())
        self.assertEqual(response.json()["status"], "pending")
        self.assertFalse(response.json()["is_live"])
        self.assertEqual(Campaign.objects.get().created_by, self.owner)
        self.assertEqual(len(self.client.get(self.url()).json()), 1)

    def test_validation(self):
        start = self.now + timedelta(days=1)
        for starts, ends in ((start, start), (start, start - timedelta(hours=1)),
                             (self.now - timedelta(days=3), self.now - timedelta(days=1))):
            with self.subTest(starts=starts, ends=ends):
                response = self.client.post(self.url(), {
                    "title": "X", "starts_at": starts.isoformat(),
                    "ends_at": ends.isoformat()}, format="json")
                self.assertEqual(response.status_code, 400)

    def test_only_own_restaurant(self):
        response = self.client.post(self.url(self.other.pk), {
            "title": "X", "starts_at": self.now.isoformat(),
            "ends_at": (self.now + timedelta(days=1)).isoformat()}, format="json")
        self.assertEqual(response.status_code, 403)
        foreign = self.campaign(status="pending", restaurant=self.other)
        self.assertEqual(
            self.client.delete(f"/api/business/campaigns/{foreign.pk}/").status_code, 403)

    def test_withdraw_only_pending(self):
        pending, approved = self.campaign("pending"), self.campaign("approved")
        self.assertEqual(
            self.client.delete(f"/api/business/campaigns/{pending.pk}/").status_code, 204)
        self.assertEqual(
            self.client.delete(f"/api/business/campaigns/{approved.pk}/").status_code, 400)

    def test_public_shows_only_live_approved(self):
        live = self.campaign("approved")
        self.campaign("pending")
        self.campaign("rejected")
        self.campaign("removed")
        self.campaign("approved", start=2, end=5)     # henüz başlamadı
        self.campaign("approved", start=-5, end=-1)   # süresi doldu
        hidden = Restaurant.objects.create(name="Pasif", address="a", is_active=False)
        self.campaign("approved", restaurant=hidden)

        self.client.force_authenticate(None)  # ana sayfa: giriş gerekmez
        body = self.client.get("/api/campaigns/").json()

        self.assertEqual([c["id"] for c in body], [live.pk])
        self.assertEqual(body[0]["restaurant"], {"id": self.restaurant.pk,
                                                 "name": "Lokanta"})
        self.assertNotIn("admin_note", body[0])

    def test_approve_reject_remove(self):
        pending = self.campaign("pending")
        services.approve_campaign(pending, self.admin)
        pending.refresh_from_db()
        self.assertEqual((pending.status, pending.reviewed_by), ("approved", self.admin))
        self.assertTrue(pending.is_live)

        services.remove_campaign(pending, self.admin)
        pending.refresh_from_db()
        self.assertEqual(pending.status, "removed")
        self.assertFalse(pending.is_live)

        with self.assertRaises(services.PromotionError):
            services.approve_campaign(pending, self.admin)
        expired = self.campaign("pending", start=-5, end=-1)
        with self.assertRaises(services.PromotionError):
            services.approve_campaign(expired, self.admin)

        rejected = self.campaign("pending")
        services.reject_campaign(rejected, self.admin)
        self.assertEqual(Campaign.objects.get(pk=rejected.pk).status, "rejected")
        self.assertEqual(
            sorted(AuditLog.objects.values_list("action", flat=True)),
            ["approve", "reject", "update"])

    def test_admin_action(self):
        pending = self.campaign("pending")
        self.client.force_login(self.admin)
        url = reverse("admin:promotions_campaign_changelist")
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.post(url, {"action": "approve", "_selected_action": [pending.pk]})
        self.assertEqual(Campaign.objects.get(pk=pending.pk).status, "approved")


class SponsorTests(Base):
    def url(self, pk=None):
        return f"/api/business/restaurants/{pk or self.restaurant.pk}/sponsor-applications/"

    def test_apply_once_and_approve_makes_featured(self):
        response = self.client.post(self.url(), {"message": "Öne çıkmak isteriz"})
        self.assertEqual(response.status_code, 201, response.json())
        self.assertEqual(self.client.post(self.url(), {}).status_code, 400)  # bekleyen var
        self.assertEqual(self.client.post(self.url(self.other.pk), {}).status_code, 403)

        services.approve_sponsor(SponsorApplication.objects.get(), self.admin)

        body = self.client.get(self.url()).json()
        self.assertTrue(body["is_sponsored"])
        self.assertEqual(body["results"][0]["status"], "approved")
        self.assertEqual(self.client.post(self.url(), {}).status_code, 400)  # zaten sponsor

        self.client.force_authenticate(None)
        featured = self.client.get("/api/restaurants/featured/").json()
        self.assertEqual(featured["label"], "Sponsorlu")
        self.assertEqual([r["name"] for r in featured["results"]], ["Lokanta"])
        self.assertTrue(featured["results"][0]["is_sponsored"])

    def test_sponsorship_does_not_change_rating_or_order(self):
        Restaurant.objects.filter(pk=self.other.pk).update(average_rating=4)
        Restaurant.objects.filter(pk=self.restaurant.pk).update(average_rating=2)
        before = [r["name"] for r in self.client.get(
            "/api/restaurants/", {"ordering": "-average_rating"}).json()["results"]]

        Sponsorship.objects.create(restaurant=self.restaurant)

        results = self.client.get(
            "/api/restaurants/", {"ordering": "-average_rating"}).json()["results"]
        self.assertEqual([r["name"] for r in results], before)
        self.assertEqual({r["name"]: r["is_sponsored"] for r in results},
                         {"Başkası": False, "Lokanta": True})
        self.restaurant.refresh_from_db()
        self.assertEqual(float(self.restaurant.average_rating), 2.0)

    def test_end_sponsorship_and_stats_count(self):
        sponsorship = Sponsorship.objects.create(restaurant=self.restaurant)
        Sponsorship.objects.create(restaurant=self.other, is_active=False)
        self.assertEqual(self.client.get("/api/stats/").json()["sponsored_restaurants"], 1)

        services.end_sponsorship(sponsorship, self.admin)

        self.assertEqual(self.client.get("/api/stats/").json()["sponsored_restaurants"], 0)
        self.assertEqual(self.client.get("/api/restaurants/featured/").json()["results"], [])
        self.assertTrue(AuditLog.objects.filter(note="Sponsorluk sonlandırıldı.").exists())

    def test_reject(self):
        application = SponsorApplication.objects.create(
            restaurant=self.restaurant, created_by=self.owner)
        services.reject_sponsor(application, self.admin)
        self.assertFalse(Sponsorship.objects.exists())
        self.assertEqual(SponsorApplication.objects.get().status, "rejected")
