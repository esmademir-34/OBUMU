from datetime import time
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase

from audit.models import AuditLog
from products.models import Category, MenuItem, Product
from restaurants.models import OpeningHour, Restaurant

from . import changes
from .models import BusinessApplication, ChangeRecord, RestaurantManager
from .services import ApplicationError, approve_application, reject_application

APPLICATION = {
    "restaurant_name": "Yeni Lokanta",
    "contact_first_name": "Ali",
    "contact_last_name": "Veli",
    "phone": "0555 111 22 33",
    "email": "isletme@example.com",
    "address": "Erdemli merkez",
    "description": "Ev yemekleri",
}


def make_user(name, **extra):
    return User.objects.create_user(name, f"{name}@example.com", "Parola-123", **extra)


class ApplicationTests(APITestCase):
    url = "/api/business/applications/"

    def setUp(self):
        self.user = make_user("sahip")
        self.admin = make_user("yonetici", is_staff=True, is_superuser=True)
        self.client.force_authenticate(self.user)

    def test_requires_login(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(self.url, APPLICATION).status_code, 401)

    def test_apply_and_list_own(self):
        response = self.client.post(self.url, APPLICATION)

        self.assertEqual(response.status_code, 201, response.json())
        body = response.json()
        self.assertEqual(body["status"], "pending")
        self.assertEqual(body["phone"], "05551112233")
        self.assertEqual([a["id"] for a in self.client.get(self.url).json()], [body["id"]])

        other = make_user("baska")
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(self.url).json(), [])

    def test_required_fields_and_description_optional(self):
        response = self.client.post(self.url, {})
        self.assertEqual(
            set(response.json()),
            {"restaurant_name", "contact_first_name", "contact_last_name",
             "phone", "email", "address"},
        )
        data = {**APPLICATION}
        data.pop("description")
        self.assertEqual(self.client.post(self.url, data).status_code, 201)

    def test_invalid_phone_and_blank_name(self):
        response = self.client.post(self.url, {**APPLICATION, "phone": "123"})
        self.assertIn("phone", response.json())
        response = self.client.post(self.url, {**APPLICATION, "restaurant_name": "   "})
        self.assertEqual(response.status_code, 400)

    def test_only_one_pending_application(self):
        self.client.post(self.url, APPLICATION)
        response = self.client.post(self.url, APPLICATION)
        self.assertEqual(response.status_code, 400)

    def test_cannot_set_status_or_restaurant_yourself(self):
        restaurant = Restaurant.objects.create(name="R", address="a")
        response = self.client.post(
            self.url, {**APPLICATION, "status": "approved", "restaurant": restaurant.pk}
        )
        application = BusinessApplication.objects.get(pk=response.json()["id"])
        self.assertEqual(application.status, "pending")
        self.assertIsNone(application.restaurant)

    # --- yönetici onayı ---------------------------------------------------
    def _application(self, **extra):
        return BusinessApplication.objects.create(
            applicant=self.user, **{**APPLICATION, "phone": "05551112233"}, **extra
        )

    def test_cannot_approve_without_phone_verification(self):
        application = self._application()
        with self.assertRaises(ApplicationError):
            approve_application(application, self.admin)
        self.assertFalse(RestaurantManager.objects.exists())

    def test_approve_creates_restaurant_and_manager_and_logs(self):
        application = self._application(phone_verified=True)

        approve_application(application, self.admin)

        application.refresh_from_db()
        self.assertEqual(application.status, "approved")
        self.assertEqual(application.reviewed_by, self.admin)
        restaurant = application.restaurant
        self.assertEqual(restaurant.name, "Yeni Lokanta")
        self.assertTrue(RestaurantManager.objects.filter(
            user=self.user, restaurant=restaurant, is_active=True).exists())
        log = AuditLog.objects.get(action="approve")
        self.assertEqual(log.admin_username, "yonetici")
        self.assertEqual(log.changes["restaurant"]["new"], restaurant.pk)

        with self.assertRaises(ApplicationError):  # ikinci kez onaylanamaz
            approve_application(application, self.admin)

    def test_approve_links_existing_restaurant(self):
        existing = Restaurant.objects.create(name="Var Olan", address="a")
        application = self._application(phone_verified=True, restaurant=existing)

        approve_application(application, self.admin)

        self.assertEqual(Restaurant.objects.count(), 1)
        self.assertTrue(RestaurantManager.objects.filter(restaurant=existing).exists())

    def test_reject(self):
        application = self._application()
        reject_application(application, self.admin)
        application.refresh_from_db()
        self.assertEqual(application.status, "rejected")
        self.assertFalse(RestaurantManager.objects.exists())
        self.assertTrue(AuditLog.objects.filter(action="reject").exists())


class PanelTestCase(APITestCase):
    def setUp(self):
        self.owner = make_user("sahip")
        self.stranger = make_user("yabanci")
        self.admin = make_user("yonetici", is_staff=True, is_superuser=True)
        self.restaurant = Restaurant.objects.create(
            name="Lokanta", address="Eski adres", phone="03241112233"
        )
        self.other = Restaurant.objects.create(name="Başkası", address="a")
        RestaurantManager.objects.create(user=self.owner, restaurant=self.restaurant)
        self.product = Product.objects.create(
            category=Category.objects.create(name="Döner"), name="Tavuk Döner"
        )
        self.client.force_authenticate(self.owner)

    def url(self, *parts):
        return "/api/business/" + "/".join(str(p) for p in parts) + "/"


class PanelAccessTests(PanelTestCase):
    def test_lists_only_managed_restaurants(self):
        body = self.client.get(self.url("restaurants")).json()
        self.assertEqual([r["name"] for r in body], ["Lokanta"])

        self.client.force_authenticate(self.stranger)
        self.assertEqual(self.client.get(self.url("restaurants")).json(), [])

    def test_cannot_touch_other_restaurants(self):
        item = MenuItem.objects.create(
            restaurant=self.other, product=self.product, price=Decimal("50")
        )
        for method, url, data in (
            ("get", self.url("restaurants", self.other.pk), None),
            ("patch", self.url("restaurants", self.other.pk), {"name": "X"}),
            ("put", self.url("restaurants", self.other.pk, "hours"), {"hours": []}),
            ("post", self.url("restaurants", self.other.pk, "menu"),
             {"product": self.product.pk, "price": "10"}),
            ("patch", self.url("menu-items", item.pk), {"price": "1"}),
            ("delete", self.url("menu-items", item.pk), None),
        ):
            with self.subTest(method=method, url=url):
                response = getattr(self.client, method)(url, data, format="json")
                self.assertEqual(response.status_code, 403)

        self.other.refresh_from_db()
        self.assertEqual(self.other.name, "Başkası")
        self.assertTrue(MenuItem.objects.filter(pk=item.pk, price=50).exists())
        self.assertFalse(ChangeRecord.objects.exists())

    def test_deactivated_manager_loses_access(self):
        RestaurantManager.objects.update(is_active=False)
        response = self.client.get(self.url("restaurants", self.restaurant.pk))
        self.assertEqual(response.status_code, 403)

    def test_requires_login(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url("restaurants")).status_code, 401)


class PanelRestaurantTests(PanelTestCase):
    def test_edit_publishes_immediately_and_notifies(self):
        response = self.client.patch(
            self.url("restaurants", self.restaurant.pk),
            {"address": "Yeni adres", "phone": "0324 999 88 77", "has_delivery": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.json())
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.address, "Yeni adres")
        self.assertEqual(self.restaurant.phone, "03249998877")

        record = ChangeRecord.objects.get()
        self.assertEqual(record.restaurant, self.restaurant)
        self.assertEqual(record.actor_username, "sahip")
        self.assertEqual(record.changes["address"],
                         {"old": "Eski adres", "new": "Yeni adres"})
        self.assertEqual(record.changes["phone"]["old"], "03241112233")
        self.assertFalse(record.is_read)
        self.assertIsNotNone(record.created_at)

    def test_protected_fields_cannot_be_changed(self):
        self.client.patch(
            self.url("restaurants", self.restaurant.pk),
            {"average_rating": 5, "total_reviews": 99, "is_active": False},
            format="json",
        )
        self.restaurant.refresh_from_db()
        self.assertTrue(self.restaurant.is_active)
        self.assertEqual(self.restaurant.total_reviews, 0)
        self.assertFalse(ChangeRecord.objects.exists())

    def test_no_change_no_notification(self):
        self.client.patch(self.url("restaurants", self.restaurant.pk),
                          {"address": "Eski adres"}, format="json")
        self.assertFalse(ChangeRecord.objects.exists())

    def test_hours_replace_and_notify(self):
        OpeningHour.objects.create(restaurant=self.restaurant, weekday=0,
                                   opens=time(9), closes=time(22))
        response = self.client.put(
            self.url("restaurants", self.restaurant.pk, "hours"),
            {"hours": [{"weekday": 1, "opens": "10:00", "closes": "02:00"}]},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.json())
        self.assertEqual(response.json()["hours"][0]["weekday_name"], "Salı")
        self.assertEqual(
            list(self.restaurant.hours.values_list("weekday", flat=True)), [1]
        )
        record = ChangeRecord.objects.get(target_type="opening_hours")
        self.assertEqual(record.changes["hours"],
                         {"old": [[0, "09:00", "22:00"]], "new": [[1, "10:00", "02:00"]]})

    def test_hours_validation(self):
        url = self.url("restaurants", self.restaurant.pk, "hours")
        for hours in (
            [{"weekday": 7, "opens": "10:00", "closes": "12:00"}],
            [{"weekday": 1, "opens": "25:00", "closes": "12:00"}],
            [{"weekday": 1, "opens": "10:00", "closes": "12:00"}] * 2,
        ):
            with self.subTest(hours=hours):
                response = self.client.put(url, {"hours": hours}, format="json")
                self.assertEqual(response.status_code, 400)
        self.assertFalse(ChangeRecord.objects.exists())


class PanelMenuTests(PanelTestCase):
    def test_add_change_price_delete_each_notifies(self):
        create = self.client.post(
            self.url("restaurants", self.restaurant.pk, "menu"),
            {"product": self.product.pk, "price": "120.50", "grams": 150},
            format="json",
        )
        self.assertEqual(create.status_code, 201, create.json())
        item_id = create.json()["id"]

        self.client.patch(self.url("menu-items", item_id), {"price": "130"}, format="json")
        self.assertEqual(MenuItem.objects.get(pk=item_id).price, Decimal("130"))

        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.average_price, Decimal("130.00"))

        self.assertEqual(
            self.client.delete(self.url("menu-items", item_id)).status_code, 204
        )
        self.assertFalse(MenuItem.objects.filter(pk=item_id).exists())

        actions = list(
            ChangeRecord.objects.order_by("id").values_list("action", flat=True)
        )
        self.assertEqual(actions, ["create", "update", "delete"])
        update = ChangeRecord.objects.get(action="update")
        self.assertEqual(update.changes, {"price": {"old": "120.50", "new": "130.00"}})

    def test_menu_lists_unavailable_items_too(self):
        MenuItem.objects.create(restaurant=self.restaurant, product=self.product,
                                price=Decimal("10"), is_available=False)
        body = self.client.get(self.url("restaurants", self.restaurant.pk, "menu")).json()
        self.assertEqual(len(body), 1)

    def test_price_must_be_positive(self):
        response = self.client.post(
            self.url("restaurants", self.restaurant.pk, "menu"),
            {"product": self.product.pk, "price": "0"}, format="json",
        )
        self.assertEqual(response.status_code, 400)


class RevertTests(PanelTestCase):
    def test_revert_restaurant_change(self):
        self.client.patch(self.url("restaurants", self.restaurant.pk),
                          {"address": "Yanlış adres"}, format="json")
        record = ChangeRecord.objects.get()

        changes.revert(record, self.admin)

        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.address, "Eski adres")
        record.refresh_from_db()
        self.assertIsNotNone(record.reverted_at)
        self.assertEqual(record.reverted_by, self.admin)
        log = AuditLog.objects.get(action="revert")
        self.assertEqual(log.changes["address"],
                         {"old": "Yanlış adres", "new": "Eski adres"})

        with self.assertRaises(changes.RevertError):  # iki kez geri alınmaz
            changes.revert(record, self.admin)

    def test_revert_refuses_when_changed_again(self):
        url = self.url("restaurants", self.restaurant.pk)
        self.client.patch(url, {"address": "İkinci"}, format="json")
        self.client.patch(url, {"address": "Üçüncü"}, format="json")
        older, newer = ChangeRecord.objects.order_by("id")

        with self.assertRaises(changes.RevertError):
            changes.revert(older, self.admin)

        changes.revert(newer, self.admin)
        changes.revert(older, self.admin)
        self.restaurant.refresh_from_db()
        self.assertEqual(self.restaurant.address, "Eski adres")

    def test_revert_hours(self):
        OpeningHour.objects.create(restaurant=self.restaurant, weekday=0,
                                   opens=time(9), closes=time(22))
        self.client.put(self.url("restaurants", self.restaurant.pk, "hours"),
                        {"hours": []}, format="json")

        changes.revert(ChangeRecord.objects.get(), self.admin)

        self.assertEqual(
            list(self.restaurant.hours.values_list("weekday", "opens", "closes")),
            [(0, time(9), time(22))],
        )

    def test_revert_menu_create_update_delete(self):
        item_id = self.client.post(
            self.url("restaurants", self.restaurant.pk, "menu"),
            {"product": self.product.pk, "price": "100", "name": "Dürüm"},
            format="json",
        ).json()["id"]
        self.client.patch(self.url("menu-items", item_id), {"price": "999"},
                          format="json")
        self.client.delete(self.url("menu-items", item_id))
        create, update, delete = ChangeRecord.objects.order_by("id")

        changes.revert(delete, self.admin)  # silme geri alınır → ürün geri gelir
        item = MenuItem.objects.get(pk=item_id)
        self.assertEqual((item.price, item.name), (Decimal("999"), "Dürüm"))

        changes.revert(update, self.admin)  # fiyat geri alınır
        self.assertEqual(MenuItem.objects.get(pk=item_id).price, Decimal("100"))

        changes.revert(create, self.admin)  # ekleme geri alınır → ürün silinir
        self.assertFalse(MenuItem.objects.filter(pk=item_id).exists())


class AdminAuditTests(TestCase):
    """Yönetici panelindeki işlemler kayda geçer (madde 14)."""

    def setUp(self):
        self.admin = make_user("yonetici", is_staff=True, is_superuser=True)
        self.client.force_login(self.admin)
        self.restaurant = Restaurant.objects.create(name="Lokanta", address="Adres")

    def test_admin_edit_is_logged_with_old_and_new(self):
        url = reverse("admin:restaurants_restaurant_change", args=[self.restaurant.pk])
        form = self.client.get(url).context["adminform"].form
        data = {k: v for k, v in form.initial.items() if v is not None}
        data.update({
            "name": "Lokanta 2", "address": "Adres", "city": "Mersin",
            "district": "Erdemli", "is_active": "on",
            "hours-TOTAL_FORMS": "1", "hours-INITIAL_FORMS": "0",
            "hours-MIN_NUM_FORMS": "0", "hours-MAX_NUM_FORMS": "1000",
            "hours-0-weekday": "2", "hours-0-opens": "09:00", "hours-0-closes": "18:00",
            "photos-TOTAL_FORMS": "0", "photos-INITIAL_FORMS": "0",
            "photos-MIN_NUM_FORMS": "0", "photos-MAX_NUM_FORMS": "20",
        })
        data.pop("cover_image", None)
        data.pop("has_delivery", None)

        response = self.client.post(url, data)

        self.assertEqual(response.status_code, 302, getattr(response, "context", None)
                         and response.context["adminform"].form.errors)
        log = AuditLog.objects.get(action="update", target_type="Restoran")
        self.assertEqual(log.admin_username, "yonetici")
        self.assertEqual(log.changes["name"], {"old": "Lokanta", "new": "Lokanta 2"})
        self.assertTrue(AuditLog.objects.filter(action="create",
                                                note__contains="Lokanta 2").exists())

    def test_admin_delete_is_logged(self):
        url = reverse("admin:restaurants_restaurant_delete", args=[self.restaurant.pk])
        self.client.post(url, {"post": "yes"})
        log = AuditLog.objects.get(action="delete")
        self.assertEqual(log.target_repr, "Lokanta")
        self.assertEqual(log.changes["deleted"]["name"], "Lokanta")

    def test_audit_log_is_read_only(self):
        AuditLog.objects.create(admin_username="x", action="other", target_type="t")
        log = AuditLog.objects.get()
        change = self.client.post(
            reverse("admin:audit_auditlog_change", args=[log.pk]), {"note": "sil"}
        )
        self.assertEqual(change.status_code, 403)
        delete = self.client.post(
            reverse("admin:audit_auditlog_delete", args=[log.pk]), {"post": "yes"}
        )
        self.assertEqual(delete.status_code, 403)
        self.assertTrue(AuditLog.objects.filter(pk=log.pk).exists())

    def test_admin_approve_action_and_revert_action(self):
        owner = make_user("sahip")
        application = BusinessApplication.objects.create(
            applicant=owner, **{**APPLICATION, "phone": "05551112233"},
            phone_verified=True,
        )
        self.client.post(reverse("admin:business_businessapplication_changelist"),
                         {"action": "approve", "_selected_action": [application.pk]})
        application.refresh_from_db()
        self.assertEqual(application.status, "approved")

        restaurant = application.restaurant
        record = ChangeRecord.objects.create(
            restaurant=restaurant, actor=owner, actor_username="sahip",
            target_type="restaurant", action="update", target_id=restaurant.pk,
            changes={"address": {"old": "Önce", "new": restaurant.address}},
        )
        self.client.post(reverse("admin:business_changerecord_changelist"),
                         {"action": "revert_changes", "_selected_action": [record.pk]})
        restaurant.refresh_from_db()
        self.assertEqual(restaurant.address, "Önce")

    def test_opening_notification_marks_read(self):
        record = ChangeRecord.objects.create(
            restaurant=self.restaurant, actor_username="s", target_type="restaurant",
            action="update", changes={"name": {"old": "a", "new": "b"}},
        )
        page = self.client.get(reverse("admin:business_changerecord_change",
                                       args=[record.pk]))
        self.assertEqual(page.status_code, 200)
        record.refresh_from_db()
        self.assertTrue(record.is_read)

    def test_user_admin_changes_logged_without_password(self):
        user = make_user("uye")
        url = reverse("admin:auth_user_change", args=[user.pk])
        self.client.post(url, {
            "username": "uye", "email": "uye@example.com", "is_active": "on",
            "is_staff": "on", "date_joined_0": "2026-12-13",
            "date_joined_1": "10:00:00", "initial-date_joined_0": "2026-12-13",
            "initial-date_joined_1": "10:00:00",
        })
        user.refresh_from_db()
        self.assertTrue(user.is_staff)
        log = AuditLog.objects.get(action="update", target_id=str(user.pk))
        self.assertEqual(log.changes["is_staff"], {"old": False, "new": True})
        self.assertNotIn("password", str(log.changes))
