import re
from datetime import timedelta
from unittest import mock

from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from business.models import BusinessApplication, ChangeRecord, RestaurantManager
from feedback.models import Feedback
from products.models import Category, Product
from restaurants.models import Restaurant
from users.models import UserProfile

from .models import AuditLog
from .privacy import DELETED_USERNAME
from .utils import log_admin_action


class AdminPagesSmokeTests(TestCase):
    """Yönetici panelindeki her listeleme ve ekleme sayfası hatasız açılır."""

    def test_every_admin_page_opens(self):
        self.client.force_login(User.objects.create_superuser("y", "y@example.com", "x"))
        for model, model_admin in admin.site._registry.items():
            info = (model._meta.app_label, model._meta.model_name)
            with self.subTest(model=info):
                response = self.client.get(reverse("admin:%s_%s_changelist" % info))
                self.assertEqual(response.status_code, 200)
                add = self.client.get(reverse("admin:%s_%s_add" % info))
                self.assertIn(add.status_code, (200, 403))


class ManyToManyLogTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("yonetici", "y@example.com", "x")
        self.client.force_login(self.admin)
        category = Category.objects.create(name="Menü")
        self.ayran = Product.objects.create(category=category, name="Ayran")
        self.menu = Product.objects.create(category=category, name="Tantuni + Ayran")

    def save(self, includes):
        response = self.client.post(f"/admin/products/product/{self.menu.pk}/change/", {
            "category": self.menu.category_id, "name": self.menu.name, "includes": includes,
        })
        self.assertEqual(response.status_code, 302)

    def test_includes_change_is_logged_with_old_and_new(self):
        self.save([self.ayran.pk, self.menu.pk])  # kendisi elenir, kayda da düşmez
        log = AuditLog.objects.get()
        self.assertEqual((log.admin_username, log.action), ("yonetici", "update"))
        self.assertEqual(log.changes, {"includes": {"old": [], "new": ["Ayran"]}})

        self.save([self.ayran.pk])  # değişiklik yok
        self.assertEqual(AuditLog.objects.count(), 1)

        self.save([])
        self.assertEqual(AuditLog.objects.first().changes,
                         {"includes": {"old": ["Ayran"], "new": []}})


class ForgetUsernameTests(TestCase):
    def setUp(self):
        cache.clear()  # oran sınırı sayaçları
        self.admin = User.objects.create_superuser("yonetici", "y@example.com", "x")
        self.user = User.objects.create_user("ayse", "ayse@example.com", "x")
        self.similar = User.objects.create_user("ayse2", "ayse2@example.com", "x")
        self.restaurant = Restaurant.objects.create(name="Lokanta", address="a")
        for user in (self.user, self.similar):
            ChangeRecord.objects.create(
                restaurant=self.restaurant, actor=user, actor_username=user.username,
                target_type=ChangeRecord.TARGET_RESTAURANT, action="update",
                changes={"phone": {"old": "1", "new": "2"}})
            manager = RestaurantManager.objects.create(user=user, restaurant=self.restaurant)
            log_admin_action(self.admin, "create", manager)
            log_admin_action(self.admin, "update", user,
                             changes={"username": {"old": "eski", "new": user.username}})

    def assert_forgotten(self):
        self.assertEqual(
            set(ChangeRecord.objects.values_list("actor_username", flat=True)),
            {DELETED_USERNAME, "ayse2"})
        texts = [f"{log.target_repr} {log.note} {log.changes}" for log in AuditLog.objects.all()]
        self.assertFalse([t for t in texts if re.search(r"\bayse\b", t)], texts)
        self.assertTrue([t for t in texts if t.startswith("ayse2 → Lokanta")])
        self.assertFalse(LogEntry.objects.filter(object_repr="ayse").exists())
        # Kaydın kendisi ve işlemi yapan yönetici kalır.
        self.assertEqual(ChangeRecord.objects.count(), 2)
        self.assertEqual(set(AuditLog.objects.values_list("admin_username", flat=True)),
                         {"yonetici"})

    def test_when_user_deletes_own_account(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post("/api/users/delete-account/",
                                          {"password": "x"}).status_code, 200)
        self.assert_forgotten()

    def test_when_admin_deletes_account(self):
        pk = self.user.pk
        self.client.force_login(self.admin)
        response = self.client.post(f"/admin/auth/user/{pk}/delete/", {"post": "yes"})
        self.assertEqual(response.status_code, 302)
        self.assert_forgotten()
        log = AuditLog.objects.get(action="delete")
        self.assertEqual((log.target_id, log.target_repr, log.changes),
                         (str(pk), DELETED_USERNAME, {}))


class RetentionTests(TestCase):
    """İşlem kayıtları 2 yıl saklanır; süresi dolan, yeni kayıt yazılınca silinir."""

    def test_only_records_older_than_two_years_are_deleted(self):
        user = User.objects.create_user("ayse", "a@example.com", "x")
        restaurant = Restaurant.objects.create(
            name="Lokanta", address="Adres", latitude="36.6", longitude="34.3")

        def make(days, name):
            when = timezone.now() - timedelta(days=days)
            log = AuditLog.objects.create(admin_username=name, action="other", target_type="t")
            change = ChangeRecord.objects.create(
                restaurant=restaurant, actor=user, actor_username=name,
                target_type="restaurant", action="update")
            entry = LogEntry.objects.create(user=user, object_repr=name, action_flag=2)
            AuditLog.objects.filter(pk=log.pk).update(created_at=when)
            ChangeRecord.objects.filter(pk=change.pk).update(created_at=when)
            LogEntry.objects.filter(pk=entry.pk).update(action_time=when)

        make(729, "yeni")
        make(731, "eski")
        log_admin_action(user, "other", target_type="t")

        self.assertEqual(set(AuditLog.objects.values_list("admin_username", flat=True)),
                         {"yeni", "ayse"})
        self.assertEqual(list(ChangeRecord.objects.values_list("actor_username", flat=True)),
                         ["yeni"])
        self.assertEqual(list(LogEntry.objects.values_list("object_repr", flat=True)), ["yeni"])


class ForgetPersonalValuesTests(TestCase):
    """Hesap silinince eski kişisel bilgiler işlem kayıtlarında kalmaz."""

    def setUp(self):
        cache.clear()
        self.admin = User.objects.create_superuser("yonetici", "y@example.com", "x")
        self.user = User.objects.create_user(
            "ayse", "gizli@example.com", "x", first_name="GizliAd")
        self.other = User.objects.create_user("can", "can@example.com", "x")
        UserProfile.objects.create(user=self.user, phone="05550000001",
                                   profile_photo="profile_photos/gizli.png")
        self.restaurant = Restaurant.objects.create(name="Lokanta", address="a")
        self.feedback = Feedback.objects.create(
            user=self.user, message="Bir şey bozuk.", email="gizli@example.com")

        def values(*fields):
            return {f: {"old": f"gizli-{f}", "new": f"gizli2-{f}"} for f in fields}

        for user in (self.user, self.other):
            log_admin_action(self.admin, "update", user, changes={
                **values("email", "first_name", "last_name"),
                "is_active": {"old": False, "new": True}})
        application = BusinessApplication.objects.create(
            applicant=self.user, restaurant_name="Lokanta", phone="1", email="g@example.com",
            contact_first_name="A", contact_last_name="B", address="C")
        log_admin_action(self.admin, "update", application, note="gizli not",
                         changes=values("phone", "address", "contact_first_name"))
        log_admin_action(self.admin, "approve", application,
                         changes={"manager": {"old": None, "new": "ayse"}})
        # Yöneticinin daha önce sildiği başvuru ve onun eski güncelleme kaydı.
        log_admin_action(self.admin, "update", target_type="İşletme başvurusu", target_id=999,
                         changes=values("email"))
        log_admin_action(self.admin, "delete", target_type="İşletme başvurusu", target_id=999,
                         changes={"deleted": {"applicant_id": self.user.pk,
                                              "phone": "gizli-tel"}})
        log_admin_action(self.admin, "update", self.feedback, changes=values("email"))
        log_admin_action(self.admin, "update", target_type="Yorum", target_id=5,
                         target_repr="ayse → Lokanta (4.00)", changes=values("comment"))

    def assert_forgotten(self):
        user_type = str(User._meta.verbose_name)
        logs = AuditLog.objects.exclude(target_type=user_type, target_id=str(self.other.pk))
        text = " ".join(f"{log.target_repr} {log.note} {log.changes}" for log in logs)
        self.assertNotIn("gizli", text.lower())
        self.assertNotRegex(text, r"\bayse\b")
        # Kişisel olmayan değişiklik kayıtta kalır.
        kept = logs.get(target_type=user_type, target_id=str(self.user.pk), action="update")
        self.assertEqual(kept.changes["is_active"], {"old": False, "new": True})
        # Başka üyenin kaydına dokunulmaz.
        other = AuditLog.objects.get(target_type=user_type, target_id=str(self.other.pk))
        self.assertEqual(other.changes["email"]["old"], "gizli-email")
        self.feedback.refresh_from_db()
        self.assertEqual((self.feedback.user, self.feedback.email), (None, ""))

    def test_own_deletion(self):
        self.client.force_login(self.user)
        response = self.client.post("/api/users/delete-account/", {"password": "x"})
        self.assertEqual(response.status_code, 200)
        self.assert_forgotten()

    def test_admin_deletion_also_removes_photo_file(self):
        self.client.force_login(self.admin)
        with mock.patch("django.core.files.storage.FileSystemStorage.delete") as delete:
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(f"/admin/auth/user/{self.user.pk}/delete/", {"post": "yes"})
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())
        delete.assert_called_once_with("profile_photos/gizli.png")
        self.assert_forgotten()
