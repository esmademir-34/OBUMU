from django.contrib import admin
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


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
