"""E-posta ayarını denemek için: python manage.py send_test_email adres@example.com"""
from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Ayarlı e-posta hesabından deneme e-postası gönderir."

    def add_arguments(self, parser):
        parser.add_argument("to", help="Deneme e-postasının gideceği adres")

    def handle(self, *args, **options):
        backend = settings.EMAIL_BACKEND.rsplit(".", 2)[-2]
        if backend == "console":
            self.stdout.write(self.style.WARNING(
                "Gerçek gönderim kapalı: .env'de EMAIL_HOST_USER ve EMAIL_HOST_PASSWORD "
                "boş. E-posta aşağıya (terminale) yazılacak."))
        else:
            self.stdout.write(f"Gönderen: {settings.DEFAULT_FROM_EMAIL} "
                              f"({settings.EMAIL_HOST}:{settings.EMAIL_PORT})")
        try:
            send_mail(
                "OBUMU deneme e-postası",
                "Bu e-postayı görüyorsan OBUMU e-posta ayarı çalışıyor.",
                settings.DEFAULT_FROM_EMAIL,
                [options["to"]],
                fail_silently=False,
            )
        except OSError as exc:
            raise CommandError(
                f"Gönderilemedi: {exc.__class__.__name__}: {exc}\n"
                "Gmail kullanıyorsan: normal şifre değil, 'uygulama şifresi' gerekir "
                "(Google hesabında 2 adımlı doğrulama açık olmalı)."
            ) from None
        if backend != "console":
            self.stdout.write(self.style.SUCCESS(
                f"Gönderildi. {options['to']} gelen kutusunu (ve spam klasörünü) kontrol et."))
