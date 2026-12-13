import os
import subprocess
import sys
from io import StringIO
from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework.throttling import ScopedRateThrottle

URL = "/api/users/resend-verification/"


class ResendVerificationTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.inactive = User.objects.create_user(
            "bekleyen", "bekleyen@example.com", "Parola-123", is_active=False,
            first_name="Ayşe")
        User.objects.create_user("aktif", "aktif@example.com", "Parola-123")

    def test_sends_new_link_to_unverified_account(self):
        response = self.client.post(URL, {"email": "  BEKLEYEN@example.com "})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ["bekleyen@example.com"])
        self.assertIn("/api/users/verify/", message.body)
        html = message.alternatives[0][0]
        self.assertIn("Hesabımı doğrula", html)
        self.assertIn("Ayşe", html)

        # Yeni bağlantı gerçekten çalışır.
        link = next(w for w in message.body.split() if "/verify/" in w)
        path = link[link.index("/api/"):]
        self.assertEqual(self.client.get(path).status_code, 200)
        self.inactive.refresh_from_db()
        self.assertTrue(self.inactive.is_active)

    def test_same_answer_for_unknown_or_active_email(self):
        known = self.client.post(URL, {"email": "bekleyen@example.com"}).json()
        mail.outbox.clear()
        for email in ("aktif@example.com", "yok@example.com"):
            with self.subTest(email=email):
                response = self.client.post(URL, {"email": email})
                self.assertEqual((response.status_code, response.json()), (200, known))
        self.assertEqual(mail.outbox, [])

    def test_email_required(self):
        self.assertEqual(self.client.post(URL, {}).status_code, 400)
        self.assertEqual(self.client.post(URL, {"email": ["x"]}, format="json")
                         .status_code, 400)

    def test_smtp_failure_is_503(self):
        with mock.patch("users.views.send_mail", side_effect=OSError("bağlantı yok")):
            response = self.client.post(URL, {"email": "bekleyen@example.com"})
        self.assertEqual(response.status_code, 503)

    def test_rate_limited(self):
        with mock.patch.object(ScopedRateThrottle, "THROTTLE_RATES",
                               {"resend_verification": "2/hour"}):
            codes = [self.client.post(URL, {"email": "yok@example.com"}).status_code
                     for _ in range(3)]
        self.assertEqual(codes, [200, 200, 429])


class RegisterEmailTests(APITestCase):
    def test_register_sends_html_and_text(self):
        cache.clear()
        response = self.client.post("/api/users/register/", {
            "first_name": "Ali", "last_name": "Veli", "username": "aliveli",
            "email": "ali@example.com", "phone": "05551112233",
            "password": "Guclu-Parola-123", "password2": "Guclu-Parola-123",
        })
        self.assertEqual(response.status_code, 201, response.json())
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "OBUMU hesabını doğrula")
        self.assertTrue(mail.outbox[0].alternatives)


class SendTestEmailCommandTests(TestCase):
    def test_sends(self):
        call_command("send_test_email", "deneme@example.com", stdout=StringIO())
        self.assertEqual(mail.outbox[0].to, ["deneme@example.com"])


class EmailSettingsTests(TestCase):
    """Ayarlar içe aktarılırken hesaplandığı için ayrı süreçte denenir."""

    def settings_with(self, **env):
        code = ("from django.conf import settings as s; "
                "print(s.EMAIL_BACKEND.split('.')[-2], s.DEFAULT_FROM_EMAIL, "
                "s.EMAIL_HOST_PASSWORD, s.EMAIL_USE_TLS, sep='|')")
        clean = {k: v for k, v in os.environ.items()
                 if not k.startswith("EMAIL_") and k != "DEFAULT_FROM_EMAIL"}
        # .env'deki gerçek değerler testi etkilemesin: hepsini açıkça veriyoruz.
        clean.update({"EMAIL_HOST_USER": "", "EMAIL_HOST_PASSWORD": "",
                      "DJANGO_SETTINGS_MODULE": "config.settings", **env})
        out = subprocess.run(
            [sys.executable, "-c", "import django; django.setup(); " + code],
            capture_output=True, text=True, env=clean, check=True,
        ).stdout.strip()
        return out.split("|")

    def test_console_when_no_credentials(self):
        backend, sender, *_ = self.settings_with()
        self.assertEqual(backend, "console")

    def test_smtp_when_credentials_given(self):
        backend, sender, password, tls = self.settings_with(
            EMAIL_HOST_USER="obumu@gmail.com", EMAIL_HOST_PASSWORD="abcd efgh ijkl mnop")
        self.assertEqual(backend, "smtp")
        self.assertEqual(sender, "OBUMU <obumu@gmail.com>")
        self.assertEqual(password, "abcdefghijklmnop")
        self.assertEqual(tls, "True")
