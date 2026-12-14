from unittest import mock

import cloudinary

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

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

        with mock.patch("cloudinary.uploader.destroy") as destroy:
            storage.delete(name)
        destroy.assert_called_once_with("obumu/review_photos/abc123",
                                        resource_type="image", invalidate=True)
        self.assertFalse(storage.exists(name))




class ApiRootTests(SimpleTestCase):
    def test_root_explains_api(self):
        body = self.client.get("/").json()
        self.assertEqual(body["name"], "OBUMU API")
        self.assertEqual(body["endpoints"]["restoranlar"],
                         "http://testserver/api/restaurants/")
