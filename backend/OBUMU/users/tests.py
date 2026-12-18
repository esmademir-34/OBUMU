import io
import re
import shutil
import tempfile

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from PIL import Image
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import UserProfile

STRONG_PASSWORD = "Gizli-Sifre-2026!"
TEMP_MEDIA = tempfile.mkdtemp(prefix="obumu_test_media_")


class FailingEmailBackend:
    """Test amaçlı: her gönderimde hata verir."""

    def __init__(self, *args, **kwargs):
        pass

    def send_messages(self, messages):
        raise OSError("SMTP kullanılamıyor")


def make_image_file(name="foto.png", size=(10, 10)):
    buffer = io.BytesIO()
    Image.new("RGB", size, "red").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


def register_payload(**overrides):
    payload = {
        "username": "esma",
        "email": "esma@example.com",
        "password": STRONG_PASSWORD,
        "first_name": "Esma",
        "last_name": "Yılmaz",
        "phone": "05551112233",
    }
    payload.update(overrides)
    return payload


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class UserModuleBase(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        # Throttle sayaçları testler arasında sızmasın.
        cache.clear()

    def create_user(
        self,
        username="esma",
        email="esma@example.com",
        phone="05551112233",
        password=STRONG_PASSWORD,
        is_active=True,
        with_profile=True,
    ):
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name="Esma",
            last_name="Yılmaz",
            is_active=is_active,
        )
        if with_profile:
            UserProfile.objects.create(user=user, phone=phone)
        return user

    def auth(self, user):
        token, _ = Token.objects.get_or_create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        return token


class RegisterTests(UserModuleBase):
    url = "/api/users/register/"

    def test_register_success_does_not_crash_on_phone(self):
        """11 Aralık'taki `User` nesnesinde `phone` yok hatası geri gelmemeli."""
        response = self.client.post(self.url, register_payload(), format="json")

        self.assertEqual(response.status_code, 201, response.content)
        body = response.json()
        self.assertEqual(body["username"], "esma")
        self.assertEqual(body["email"], "esma@example.com")
        # Parola ve telefon yanıtta dönmemeli (write_only).
        self.assertNotIn("password", body)
        self.assertNotIn("phone", body)

    def test_register_creates_inactive_user_and_profile(self):
        self.client.post(self.url, register_payload(), format="json")

        user = User.objects.get(username="esma")
        self.assertFalse(user.is_active)
        self.assertTrue(user.check_password(STRONG_PASSWORD))
        self.assertNotEqual(user.password, STRONG_PASSWORD)
        self.assertEqual(user.profile.phone, "05551112233")

    def test_register_sends_verification_email_with_valid_link(self):
        self.client.post(self.url, register_payload(), format="json")

        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertEqual(message.to, ["esma@example.com"])
        self.assertRegex(message.body, r"/api/users/verify/[^/]+/[^/]+/")

    def test_register_multipart_form_works(self):
        response = self.client.post(self.url, register_payload())  # multipart
        self.assertEqual(response.status_code, 201, response.content)

    def test_register_without_optional_names_does_not_500(self):
        payload = register_payload()
        del payload["first_name"]
        del payload["last_name"]

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(User.objects.get(username="esma").first_name, "")

    def test_register_requires_email(self):
        payload = register_payload()
        del payload["email"]

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.json())
        self.assertFalse(User.objects.filter(username="esma").exists())

    def test_register_requires_phone(self):
        payload = register_payload()
        del payload["phone"]

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("phone", response.json())

    def test_register_rejects_malformed_phone(self):
        response = self.client.post(
            self.url, register_payload(phone="abc-not-a-phone"), format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("phone", response.json())

    def test_register_normalizes_phone_formatting(self):
        response = self.client.post(
            self.url, register_payload(phone="0555 111 22 33"), format="json"
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(User.objects.get(username="esma").profile.phone, "05551112233")

    def test_register_duplicate_username_case_insensitive(self):
        self.create_user()
        response = self.client.post(
            self.url,
            register_payload(
                username="ESMA", email="baska@example.com", phone="05559998877"
            ),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("username", response.json())

    def test_register_duplicate_email_case_insensitive(self):
        self.create_user()
        response = self.client.post(
            self.url,
            register_payload(
                username="baska", email="ESMA@Example.com", phone="05559998877"
            ),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.json())

    def test_register_duplicate_phone(self):
        self.create_user()
        response = self.client.post(
            self.url,
            register_payload(username="baska", email="baska@example.com"),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("phone", response.json())

    def test_register_duplicate_phone_after_normalization(self):
        self.create_user()
        response = self.client.post(
            self.url,
            register_payload(
                username="baska", email="baska@example.com", phone="0555 111 22 33"
            ),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("phone", response.json())

    def test_register_rejects_weak_passwords(self):
        for index, weak in enumerate(["kisa1", "12345678", "password"]):
            with self.subTest(password=weak):
                response = self.client.post(
                    self.url,
                    register_payload(
                        password=weak,
                        username=f"kullanici{index}",
                        email=f"kullanici{index}@example.com",
                        phone=f"0555000000{index}",
                    ),
                    format="json",
                )
                self.assertEqual(response.status_code, 400, response.content)
                self.assertIn("password", response.json())

    def test_register_rejects_password_similar_to_username(self):
        response = self.client.post(
            self.url,
            register_payload(username="esmayilmaz", password="esmayilmaz"),
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.json())

    def test_register_failed_email_rolls_back_user(self):
        """E-posta gönderilemezse kullanıcı yarım kalıp kilitlenmemeli."""
        with override_settings(
            EMAIL_BACKEND="users.tests.FailingEmailBackend"
        ), self.assertLogs("users.views", level="ERROR"):
            response = self.client.post(self.url, register_payload(), format="json")

        self.assertEqual(response.status_code, 503, response.content)
        self.assertFalse(User.objects.filter(username="esma").exists())
        self.assertFalse(UserProfile.objects.filter(phone="05551112233").exists())

        # Aynı bilgilerle tekrar denenebilmeli.
        retry = self.client.post(self.url, register_payload(), format="json")
        self.assertEqual(retry.status_code, 201, retry.content)

    @override_settings(EMAIL_VERIFICATION_BASE_URL="https://obumu.example")
    def test_verification_link_uses_configured_base_url(self):
        self.client.post(self.url, register_payload(), format="json")
        self.assertIn("https://obumu.example/api/users/verify/", mail.outbox[0].body)


class VerifyEmailTests(UserModuleBase):
    def _register_and_get_link(self):
        self.client.post("/api/users/register/", register_payload(), format="json")
        match = re.search(r"/api/users/verify/[^/\s]+/[^/\s]+/", mail.outbox[0].body)
        self.assertIsNotNone(match)
        return match.group(0)

    def test_valid_link_activates_user(self):
        link = self._register_and_get_link()

        response = self.client.get(link)

        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(User.objects.get(username="esma").is_active)

    def test_second_click_reports_already_verified(self):
        link = self._register_and_get_link()
        self.client.get(link)

        response = self.client.get(link)

        self.assertEqual(response.status_code, 200)
        self.assertIn("zaten doğrulanmış", response.json()["message"])

    def test_invalid_token_rejected_and_user_stays_inactive(self):
        link = self._register_and_get_link()
        parts = link.strip("/").split("/")
        bad_link = "/" + "/".join(parts[:-1] + ["bad-token"]) + "/"

        response = self.client.get(bad_link)

        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.get(username="esma").is_active)

    def test_garbage_uid_rejected(self):
        response = self.client.get("/api/users/verify/!!!/abc-def/")
        self.assertEqual(response.status_code, 400)

    def test_unknown_uid_rejected(self):
        response = self.client.get("/api/users/verify/OTk5OQ/abc-def/")  # 9999
        self.assertEqual(response.status_code, 400)

    def test_token_of_other_user_rejected(self):
        link = self._register_and_get_link()
        other = self.create_user(
            username="digeri",
            email="digeri@example.com",
            phone="05550001122",
            is_active=False,
        )
        uid, token = link.strip("/").split("/")[-2:]
        other_uid = urlsafe_base64_encode(force_bytes(other.pk))
        self.assertNotEqual(uid, other_uid)

        response = self.client.get(f"/api/users/verify/{other_uid}/{token}/")

        self.assertEqual(response.status_code, 400)
        other.refresh_from_db()
        self.assertFalse(other.is_active)


class LoginTests(UserModuleBase):
    url = "/api/users/login/"

    def test_login_success_returns_token_and_user(self):
        user = self.create_user()

        response = self.client.post(
            self.url,
            {"email": "esma@example.com", "password": STRONG_PASSWORD},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(body["token"], Token.objects.get(user=user).key)
        self.assertEqual(body["user"]["email"], "esma@example.com")
        self.assertEqual(body["user"]["phone"], "05551112233")
        self.assertIsNone(body["user"]["profile_photo"])
        self.assertNotIn("password", body["user"])

    def test_login_email_is_case_insensitive_and_trimmed(self):
        self.create_user()
        response = self.client.post(
            self.url,
            {"email": "  ESMA@Example.com ", "password": STRONG_PASSWORD},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)

    def test_login_wrong_password(self):
        self.create_user()
        response = self.client.post(
            self.url,
            {"email": "esma@example.com", "password": "yanlis-sifre-1"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)
        self.assertNotIn("token", response.json())

    def test_login_unknown_email_gives_same_error_as_wrong_password(self):
        self.create_user()
        wrong_pw = self.client.post(
            self.url,
            {"email": "esma@example.com", "password": "yanlis-sifre-1"},
            format="json",
        )
        unknown = self.client.post(
            self.url,
            {"email": "yok@example.com", "password": "yanlis-sifre-1"},
            format="json",
        )
        self.assertEqual(unknown.status_code, 401)
        self.assertEqual(unknown.json(), wrong_pw.json())

    def test_login_inactive_account_blocked_even_with_right_password(self):
        self.create_user(is_active=False)
        response = self.client.post(
            self.url,
            {"email": "esma@example.com", "password": STRONG_PASSWORD},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertNotIn("token", response.json())
        self.assertEqual(Token.objects.count(), 0)

    def test_login_inactive_account_wrong_password_does_not_leak_status(self):
        self.create_user(is_active=False)
        response = self.client.post(
            self.url,
            {"email": "esma@example.com", "password": "yanlis-sifre-1"},
            format="json",
        )
        self.assertEqual(response.status_code, 401)

    def test_login_missing_fields(self):
        for payload in [{}, {"email": "a@b.com"}, {"password": "x"}]:
            with self.subTest(payload=payload):
                response = self.client.post(self.url, payload, format="json")
                self.assertEqual(response.status_code, 400)

    def test_login_non_string_values_do_not_500(self):
        response = self.client.post(
            self.url, {"email": ["a@b.com"], "password": {"x": 1}}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_login_with_duplicate_legacy_emails_does_not_500(self):
        """Eski/yönetici kayıtlarında aynı e-posta iki kez olabilir."""
        self.create_user(username="a", email="ortak@example.com", phone="05550000001")
        self.create_user(username="b", email="ortak@example.com", phone="05550000002")

        response = self.client.post(
            self.url,
            {"email": "ortak@example.com", "password": STRONG_PASSWORD},
            format="json",
        )

        self.assertIn(response.status_code, (200, 401), response.content)

    def test_login_user_without_profile_does_not_500(self):
        """createsuperuser ile açılan kullanıcının UserProfile'ı olmaz."""
        self.create_user(with_profile=False)

        response = self.client.post(
            self.url,
            {"email": "esma@example.com", "password": STRONG_PASSWORD},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.assertIsNone(response.json()["user"]["phone"])

    def test_login_updates_last_login(self):
        user = self.create_user()
        self.assertIsNone(user.last_login)

        self.client.post(
            self.url,
            {"email": "esma@example.com", "password": STRONG_PASSWORD},
            format="json",
        )

        user.refresh_from_db()
        self.assertIsNotNone(user.last_login)

    def test_login_reuses_existing_token(self):
        user = self.create_user()
        first = self.auth(user)
        self.client.credentials()

        response = self.client.post(
            self.url,
            {"email": "esma@example.com", "password": STRONG_PASSWORD},
            format="json",
        )
        self.assertEqual(response.json()["token"], first.key)


class ProfileTests(UserModuleBase):
    url = "/api/users/profile/"

    def test_profile_requires_authentication(self):
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.assertEqual(self.client.patch(self.url, {}, format="json").status_code, 401)

    def test_profile_rejects_invalid_token(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token yanlis")
        self.assertEqual(self.client.get(self.url).status_code, 401)

    @override_settings(LEGAL_TERMS_VERSION="")
    def test_get_profile(self):
        user = self.create_user()
        self.auth(user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "id": user.id,
                "username": "esma",
                "email": "esma@example.com",
                "first_name": "Esma",
                "last_name": "Yılmaz",
                "phone": "05551112233",
                "profile_photo": None,
                "terms": {"current_version": None, "accepted_version": None,
                          "needs_acceptance": False},
            },
        )

    def test_patch_names_and_phone(self):
        user = self.create_user()
        self.auth(user)

        response = self.client.patch(
            self.url,
            {"first_name": "Yeni", "last_name": "Ad", "phone": "0555 444 33 22"},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Yeni")
        self.assertEqual(user.last_name, "Ad")
        self.assertEqual(user.profile.phone, "05554443322")
        self.assertEqual(response.json()["phone"], "05554443322")

    def test_patch_cannot_change_username_email_or_privileges(self):
        user = self.create_user()
        self.auth(user)

        response = self.client.patch(
            self.url,
            {
                "username": "hacker",
                "email": "hacker@example.com",
                "id": 999,
                "is_staff": True,
                "is_superuser": True,
                "is_active": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.username, "esma")
        self.assertEqual(user.email, "esma@example.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.is_active)

    def test_patch_phone_taken_by_other_user(self):
        self.create_user(username="digeri", email="d@example.com", phone="05550000009")
        user = self.create_user()
        self.auth(user)

        response = self.client.patch(self.url, {"phone": "05550000009"}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("phone", response.json())
        user.profile.refresh_from_db()
        self.assertEqual(user.profile.phone, "05551112233")

    def test_patch_same_phone_is_allowed(self):
        user = self.create_user()
        self.auth(user)
        response = self.client.patch(self.url, {"phone": "05551112233"}, format="json")
        self.assertEqual(response.status_code, 200, response.content)

    def test_patch_blank_or_invalid_phone_rejected(self):
        user = self.create_user()
        self.auth(user)
        for bad in ["", "abc", "123"]:
            with self.subTest(phone=bad):
                response = self.client.patch(self.url, {"phone": bad}, format="json")
                self.assertEqual(response.status_code, 400)

    def test_user_cannot_touch_another_users_profile(self):
        victim = self.create_user(
            username="kurban", email="k@example.com", phone="05550000003"
        )
        attacker = self.create_user()
        self.auth(attacker)

        self.client.patch(self.url, {"first_name": "Ele geçirildi"}, format="json")

        victim.refresh_from_db()
        self.assertEqual(victim.first_name, "Esma")

    def test_upload_profile_photo(self):
        user = self.create_user()
        self.auth(user)

        response = self.client.patch(
            self.url, {"profile_photo": make_image_file()}, format="multipart"
        )

        self.assertEqual(response.status_code, 200, response.content)
        url = response.json()["profile_photo"]
        self.assertTrue(url.startswith("http://testserver/media/profile_photos/"), url)
        user.profile.refresh_from_db()
        self.assertTrue(user.profile.profile_photo.name.startswith("profile_photos/"))

    def test_upload_non_image_rejected(self):
        user = self.create_user()
        self.auth(user)

        response = self.client.patch(
            self.url,
            {
                "profile_photo": SimpleUploadedFile(
                    "x.png", b"bu resim degil", content_type="image/png"
                )
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("profile_photo", response.json())

    @override_settings(PROFILE_PHOTO_MAX_BYTES=100)
    def test_upload_too_large_rejected(self):
        user = self.create_user()
        self.auth(user)

        response = self.client.patch(
            self.url,
            {"profile_photo": make_image_file(size=(200, 200))},
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("profile_photo", response.json())

    def test_remove_profile_photo_with_null(self):
        user = self.create_user()
        self.auth(user)
        self.client.patch(
            self.url, {"profile_photo": make_image_file()}, format="multipart"
        )

        response = self.client.patch(self.url, {"profile_photo": None}, format="json")

        self.assertEqual(response.status_code, 200, response.content)
        self.assertIsNone(response.json()["profile_photo"])

    def test_put_without_fields_does_not_break(self):
        user = self.create_user()
        self.auth(user)
        response = self.client.put(self.url, {}, format="json")
        self.assertEqual(response.status_code, 200, response.content)

    def test_get_profile_user_without_profile_does_not_500(self):
        user = self.create_user(with_profile=False)
        self.auth(user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200, response.content)
        self.assertIsNone(response.json()["phone"])

    def test_patch_phone_creates_missing_profile(self):
        user = self.create_user(with_profile=False)
        self.auth(user)

        response = self.client.patch(self.url, {"phone": "05557776655"}, format="json")

        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(UserProfile.objects.get(user=user).phone, "05557776655")

    def test_patch_names_without_profile_does_not_500(self):
        user = self.create_user(with_profile=False)
        self.auth(user)

        response = self.client.patch(self.url, {"first_name": "Yeni"}, format="json")

        self.assertEqual(response.status_code, 200, response.content)
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Yeni")

    def test_patch_photo_without_profile_asks_for_phone_first(self):
        user = self.create_user(with_profile=False)
        self.auth(user)

        response = self.client.patch(
            self.url, {"profile_photo": make_image_file()}, format="multipart"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("phone", response.json())


class ChangePasswordTests(UserModuleBase):
    url = "/api/users/change-password/"
    new_password = "Yeni-Sifre-2027!"

    def test_requires_authentication(self):
        response = self.client.post(
            self.url, {"old_password": "x", "new_password": self.new_password}
        )
        self.assertEqual(response.status_code, 401)

    def test_change_password_success_revokes_token(self):
        user = self.create_user()
        self.auth(user)

        response = self.client.post(
            self.url,
            {"old_password": STRONG_PASSWORD, "new_password": self.new_password},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        user.refresh_from_db()
        self.assertTrue(user.check_password(self.new_password))
        self.assertFalse(user.check_password(STRONG_PASSWORD))
        self.assertFalse(Token.objects.filter(user=user).exists())

        # Eski token artık çalışmamalı.
        self.assertEqual(self.client.get("/api/users/profile/").status_code, 401)

        # Yeni şifreyle giriş yapılabilmeli.
        self.client.credentials()
        login = self.client.post(
            "/api/users/login/",
            {"email": "esma@example.com", "password": self.new_password},
            format="json",
        )
        self.assertEqual(login.status_code, 200)

    def test_wrong_old_password(self):
        user = self.create_user()
        self.auth(user)

        response = self.client.post(
            self.url,
            {"old_password": "yanlis-eski-1", "new_password": self.new_password},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("old_password", response.json())
        user.refresh_from_db()
        self.assertTrue(user.check_password(STRONG_PASSWORD))
        self.assertTrue(Token.objects.filter(user=user).exists())

    def test_weak_new_password_rejected(self):
        user = self.create_user()
        self.auth(user)

        response = self.client.post(
            self.url,
            {"old_password": STRONG_PASSWORD, "new_password": "12345678"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("new_password", response.json())

    def test_missing_fields(self):
        user = self.create_user()
        self.auth(user)
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("old_password", response.json())
        self.assertIn("new_password", response.json())


class LogoutTests(UserModuleBase):
    url = "/api/users/logout/"

    def test_requires_authentication(self):
        self.assertEqual(self.client.post(self.url).status_code, 401)

    def test_logout_deletes_token(self):
        user = self.create_user()
        self.auth(user)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Token.objects.filter(user=user).exists())
        self.assertEqual(self.client.get("/api/users/profile/").status_code, 401)

    def test_second_logout_with_same_token_is_unauthorized(self):
        user = self.create_user()
        self.auth(user)
        self.client.post(self.url)

        self.assertEqual(self.client.post(self.url).status_code, 401)

    def test_logout_with_session_auth_and_no_token_does_not_500(self):
        user = self.create_user()
        self.client.force_login(user)  # oturum kimlik doğrulaması, token yok
        self.assertFalse(Token.objects.filter(user=user).exists())

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 200, response.content)


class ThrottleTests(UserModuleBase):
    def test_login_is_rate_limited(self):
        self.create_user()
        statuses = []
        for _ in range(25):
            response = self.client.post(
                "/api/users/login/",
                {"email": "esma@example.com", "password": "yanlis-sifre-1"},
                format="json",
            )
            statuses.append(response.status_code)

        self.assertEqual(statuses[0], 401)
        self.assertIn(429, statuses)


class PublicProfileTests(APITestCase):
    def setUp(self):
        from restaurants.models import Restaurant
        from reviews.models import Review

        self.viewer = User.objects.create_user("bakan", "bakan@example.com", "x")
        self.ayse = User.objects.create_user(
            "ayse", "ayse@example.com", "x", first_name="Ayşe", last_name="Y"
        )
        UserProfile.objects.create(user=self.ayse, phone="05551112233")
        self.restaurant = Restaurant.objects.create(name="Tantuni", address="adres")
        self.hidden = Restaurant.objects.create(
            name="Kapalı", address="adres", is_active=False
        )

        def review(restaurant, score):
            return Review.objects.create(
                user=self.ayse, restaurant=restaurant, comment="yorum",
                score_overall=score, score_taste=score, score_value=score,
                score_service=score, score_cleanliness=score,
            )

        review(self.restaurant, 5)
        review(self.restaurant, 3)
        review(self.hidden, 1)  # pasif restoran: profilde görünmez

        self.client.force_authenticate(self.viewer)
        self.url = "/api/users/profiles/ayse/"

    def test_requires_login(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.assertEqual(self.client.get(self.url + "reviews/").status_code, 401)

    def test_profile_shows_only_public_fields(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200, response.content)
        body = response.json()
        self.assertEqual(body["username"], "ayse")
        self.assertEqual(body["first_name"], "Ayşe")
        self.assertEqual(body["total_reviews"], 2)
        self.assertEqual(body["average_score_given"], 4.0)
        self.assertFalse(body["is_me"])
        for private in ("email", "phone", "favorites", "id"):
            self.assertNotIn(private, body)
        self.assertNotIn("05551112233", str(body))
        self.assertNotIn("ayse@example.com", str(body))

    def test_is_me_on_own_profile(self):
        self.client.force_authenticate(self.ayse)
        self.assertTrue(self.client.get(self.url).json()["is_me"])

    def test_profile_reviews(self):
        body = self.client.get(self.url + "reviews/").json()

        self.assertEqual(body["count"], 2)
        self.assertEqual(
            {r["restaurant"]["name"] for r in body["results"]}, {"Tantuni"}
        )
        self.assertFalse(any(r["is_mine"] for r in body["results"]))

    def test_user_without_reviews(self):
        self.assertEqual(
            self.client.get("/api/users/profiles/bakan/").json()["average_score_given"],
            None,
        )

    def test_unknown_or_inactive_user_is_404(self):
        self.ayse.is_active = False
        self.ayse.save()

        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.get(self.url + "reviews/").status_code, 404)
        self.assertEqual(
            self.client.get("/api/users/profiles/yok/").status_code, 404
        )

    def test_username_with_special_characters(self):
        User.objects.create_user("a.b+c@d-e_f", "x@example.com", "x")
        self.assertEqual(
            self.client.get("/api/users/profiles/a.b+c@d-e_f/").status_code, 200
        )
