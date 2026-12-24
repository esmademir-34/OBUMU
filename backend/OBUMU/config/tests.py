from unittest import mock

import cloudinary

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings

from .storage import CloudinaryMediaStorage


class CloudinaryStorageTests(SimpleTestCase):
    @mock.patch("cloudinary.uploader.upload",
                return_value={"public_id": "obumu/review_photos/abc123", "format": "jpg"})
    def test_save_url_delete(self, upload):
        storage = CloudinaryMediaStorage()
        name = storage.save("review_photos/foto.jpg",
                            SimpleUploadedFile("foto.jpg", b"x"))

        self.assertEqual(name, "obumu/review_photos/abc123.jpg")
        self.assertEqual(upload.call_args.kwargs["folder"], "obumu/review_photos")
        self.assertEqual(upload.call_args.kwargs["resource_type"], "image")

        cloudinary.config(cloud_name="demo")
        url = storage.url(name)
        self.assertTrue(url.startswith("https://"))
        self.assertTrue(url.endswith("/obumu/review_photos/abc123.jpg"))

        with mock.patch("cloudinary.uploader.destroy",
                        return_value={"result": "ok"}) as destroy:
            storage.delete(name)
        destroy.assert_called_once_with("obumu/review_photos/abc123",
                                        resource_type="image", invalidate=True)
        self.assertFalse(storage.exists(name))

        with mock.patch("cloudinary.uploader.destroy", return_value={"result": "not found"}):
            with self.assertLogs("config.storage", "ERROR"):
                storage.delete(name)




class ApiRootTests(SimpleTestCase):
    def test_root_explains_api(self):
        body = self.client.get("/").json()
        self.assertEqual(body["name"], "OBUMU API")
        self.assertEqual(body["endpoints"]["restoranlar"],
                         "http://testserver/api/restaurants/")


class SeoTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()  # site haritası 1 saat önbellekte kalır

    @override_settings(SITE_URL="https://obumu.com.tr")
    def test_sitemap_lists_public_pages_and_active_restaurants(self):
        from restaurants.models import Restaurant
        active = Restaurant.objects.create(name="Açık", address="a")
        passive = Restaurant.objects.create(name="Pasif", address="a", is_active=False)

        response = self.client.get("/sitemap.xml")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/xml; charset=utf-8")
        body = response.content.decode()
        self.assertIn("<loc>https://obumu.com.tr/</loc>", body)
        self.assertIn("<loc>https://obumu.com.tr/karsilastirma</loc>", body)
        self.assertIn(f"<loc>https://obumu.com.tr/restoran/{active.pk}</loc><lastmod>", body)
        self.assertNotIn(f"/restoran/{passive.pk}<", body)

    @override_settings(SITE_URL="https://obumu.com.tr/")
    def test_robots_points_to_sitemap(self):
        body = self.client.get("/robots.txt").content.decode()
        self.assertIn("Sitemap: https://obumu.com.tr/sitemap.xml", body)
        self.assertIn("Disallow: /profil", body)
