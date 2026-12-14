import shutil
import tempfile
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.test import APITestCase

from restaurants.models import MAX_GALLERY_PHOTOS, Restaurant, RestaurantPhoto

from . import changes
from .models import ChangeRecord, RestaurantManager

MEDIA = tempfile.mkdtemp()


def image_file(name="foto.png"):
    buffer = BytesIO()
    Image.new("RGB", (4, 4), "orange").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


@override_settings(MEDIA_ROOT=MEDIA)
class GalleryTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.owner = User.objects.create_user("sahip", "s@example.com", "x")
        self.admin = User.objects.create_user("yonetici", "y@example.com", "x",
                                              is_staff=True, is_superuser=True)
        self.restaurant = Restaurant.objects.create(name="Lokanta", address="a")
        self.other = Restaurant.objects.create(name="Başkası", address="a")
        RestaurantManager.objects.create(user=self.owner, restaurant=self.restaurant)
        self.client.force_authenticate(self.owner)
        self.url = f"/api/business/restaurants/{self.restaurant.pk}/photos/"

    def upload(self, caption="", url=None, order=None):
        data = {"image": image_file(), "caption": caption}
        if order is not None:
            data["order"] = order
        return self.client.post(url or self.url, data, format="multipart")

    def test_add_list_edit_delete_each_notifies(self):
        created = self.upload("İç mekân", order=2)
        self.assertEqual(created.status_code, 201, created.json())
        photo_id = created.json()["id"]
        self.assertTrue(created.json()["image"].startswith("http"))
        self.upload("Dış görünüş", order=1)

        listed = self.client.get(self.url).json()
        self.assertEqual([p["caption"] for p in listed], ["Dış görünüş", "İç mekân"])

        edit = self.client.patch(f"/api/business/photos/{photo_id}/",
                                 {"caption": "Bahçe"}, format="json")
        self.assertEqual(edit.status_code, 200)
        self.assertEqual(RestaurantPhoto.objects.get(pk=photo_id).caption, "Bahçe")

        self.assertEqual(
            self.client.delete(f"/api/business/photos/{photo_id}/").status_code, 204)

        actions = list(ChangeRecord.objects.filter(target_type="photo")
                       .order_by("id").values_list("action", flat=True))
        self.assertEqual(actions, ["create", "create", "update", "delete"])
        update = ChangeRecord.objects.get(action="update")
        self.assertEqual(update.changes, {"caption": {"old": "İç mekân", "new": "Bahçe"}})

    def test_limit(self):
        for _ in range(MAX_GALLERY_PHOTOS):
            RestaurantPhoto.objects.create(restaurant=self.restaurant, image="x.png")
        response = self.upload()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.restaurant.photos.count(), MAX_GALLERY_PHOTOS)

    def test_validation(self):
        self.assertEqual(self.client.post(self.url, {}, format="multipart").status_code, 400)
        fake = SimpleUploadedFile("x.png", b"resim degil", content_type="image/png")
        self.assertEqual(
            self.client.post(self.url, {"image": fake}, format="multipart").status_code, 400)
        with self.settings(BUSINESS_PHOTO_MAX_BYTES=10):
            self.assertEqual(self.upload().status_code, 400)

    def test_only_own_restaurant(self):
        foreign = RestaurantPhoto.objects.create(restaurant=self.other, image="x.png")
        other_url = f"/api/business/restaurants/{self.other.pk}/photos/"
        self.assertEqual(self.upload(url=other_url).status_code, 403)
        self.assertEqual(self.client.get(other_url).status_code, 403)
        self.assertEqual(self.client.patch(f"/api/business/photos/{foreign.pk}/",
                                           {"caption": "x"}, format="json").status_code, 403)
        self.assertEqual(
            self.client.delete(f"/api/business/photos/{foreign.pk}/").status_code, 403)
        self.assertTrue(RestaurantPhoto.objects.filter(pk=foreign.pk).exists())

    def test_image_cannot_be_swapped_by_patch(self):
        photo_id = self.upload("A").json()["id"]
        before = RestaurantPhoto.objects.get(pk=photo_id).image.name
        self.client.patch(f"/api/business/photos/{photo_id}/",
                          {"image": image_file("baska.png")}, format="multipart")
        self.assertEqual(RestaurantPhoto.objects.get(pk=photo_id).image.name, before)

    def test_revert_delete_and_create(self):
        photo_id = self.upload("Yanlışlıkla silinen").json()["id"]
        name = RestaurantPhoto.objects.get(pk=photo_id).image.name
        self.client.delete(f"/api/business/photos/{photo_id}/")
        create, delete = ChangeRecord.objects.order_by("id")

        changes.revert(delete, self.admin)
        restored = RestaurantPhoto.objects.get(pk=photo_id)
        self.assertEqual((restored.image.name, restored.caption),
                         (name, "Yanlışlıkla silinen"))

        changes.revert(create, self.admin)
        self.assertFalse(RestaurantPhoto.objects.filter(pk=photo_id).exists())

    def test_detail_shows_gallery_list_does_not(self):
        self.upload("Salon", order=0)
        detail = self.client.get(f"/api/restaurants/{self.restaurant.pk}/").json()
        self.assertEqual([p["caption"] for p in detail["photos"]], ["Salon"])
        self.assertTrue(detail["photos"][0]["image"].startswith("http://testserver/"))

        listed = self.client.get("/api/restaurants/").json()["results"]
        self.assertNotIn("photos", listed[0])

    def test_admin_can_add_gallery_photo_and_it_is_logged(self):
        from audit.models import AuditLog

        self.client.force_login(self.admin)
        url = reverse("admin:restaurants_restaurant_change", args=[self.restaurant.pk])
        page = self.client.get(url)
        self.assertContains(page, "Galeri")
        form = page.context["adminform"].form
        data = {k: v for k, v in form.initial.items() if v is not None}
        for key in ("cover_image", "has_delivery"):
            data.pop(key, None)
        data.update({
            "is_active": "on",
            "hours-TOTAL_FORMS": "0", "hours-INITIAL_FORMS": "0",
            "hours-MIN_NUM_FORMS": "0", "hours-MAX_NUM_FORMS": "1000",
            "photos-TOTAL_FORMS": "1", "photos-INITIAL_FORMS": "0",
            "photos-MIN_NUM_FORMS": "0", "photos-MAX_NUM_FORMS": "20",
            "photos-0-image": image_file(), "photos-0-caption": "Yönetici yükledi",
            "photos-0-order": "0",
        })
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.restaurant.photos.get().caption, "Yönetici yükledi")
        self.assertTrue(AuditLog.objects.filter(action="create",
                                                target_type="Galeri fotoğrafı").exists())
