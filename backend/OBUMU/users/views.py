import logging

from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth.models import update_last_login
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils.encoding import force_bytes, force_str
from django.utils.html import escape
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from rest_framework import generics, status
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from django.db.models import Avg, Count, F
from django.shortcuts import get_object_or_404

from reviews.models import SCORE_FIELDS, Review
from reviews.serializers import ReviewSerializer
from reviews.views import ReviewPagination, reviews_queryset

from .models import is_closed
from .serializers import (
    RegisterSerializer,
    UserProfileSerializer,
    ChangePasswordSerializer,
    get_profile,
)

logger = logging.getLogger(__name__)

INVALID_LOGIN_MESSAGE = "E-posta veya şifre hatalı."
CLOSED_ACCOUNT_MESSAGE = (
    "Hesabın kapatılmış. Bunun bir hata olduğunu düşünüyorsan \"Sorun bildir\" "
    "sayfasından bize yaz."
)


class VerificationEmailUnavailable(APIException):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = {
        "error": (
            "Doğrulama e-postası şu an gönderilemedi. "
            "Kaydın oluşturulmadı; lütfen biraz sonra tekrar dene."
        )
    }
    default_code = "verification_email_unavailable"


def build_verification_link(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)

    path = reverse('verify-email', kwargs={'uidb64': uid, 'token': token})
    base_url = settings.EMAIL_VERIFICATION_BASE_URL.rstrip('/')

    return f"{base_url}{path}"


def send_verification_email(user):
    """Doğrulama e-postasını gönderir (düz metin + HTML). Hata olursa OSError fırlatır."""
    link = build_verification_link(user)
    name = escape(user.first_name or user.username)
    send_mail(
        subject="OBUMU hesabını doğrula",
        message=(
            f"Merhaba {user.first_name or user.username},\n\n"
            f"OBUMU hesabını doğrulamak için bu bağlantıya tıkla:\n{link}\n\n"
            "Bu hesabı sen açmadıysan bu e-postayı yok sayabilirsin.\n"
        ),
        html_message=(
            f"<p>Merhaba {name},</p>"
            "<p>OBUMU hesabını doğrulamak için aşağıdaki düğmeye tıkla:</p>"
            f'<p><a href="{escape(link)}" style="display:inline-block;padding:10px 18px;'
            'background:#c2410c;color:#fff;border-radius:6px;text-decoration:none">'
            "Hesabımı doğrula</a></p>"
            f'<p style="color:#666;font-size:13px">Düğme çalışmazsa bu adresi tarayıcına '
            f"yapıştır:<br>{escape(link)}</p>"
            '<p style="color:#666;font-size:13px">Bu hesabı sen açmadıysan bu e-postayı '
            "yok sayabilirsin.</p>"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'register'

    def perform_create(self, serializer):
        # Kullanıcı kaydı ve e-posta gönderimi tek transaction içinde yapılır:
        # e-posta gönderilemezse kayıt geri alınır, kullanıcı adı/e-posta/telefon
        # kilitli ve doğrulanamaz bir hesapta takılı kalmaz.
        try:
            with transaction.atomic():
                user = serializer.save()

                send_verification_email(user)
        except IntegrityError:
            # Eşzamanlı kayıtta benzersizlik kısıtı ön doğrulamayı atlatabilir.
            raise ValidationError({
                "non_field_errors": [
                    "Bu bilgilerle kayıt tamamlanamadı. "
                    "Kullanıcı adı, e-posta veya telefon kullanımda olabilir."
                ]
            })
        except OSError:
            # smtplib.SMTPException ve ağ hataları OSError altındadır.
            logger.exception("Doğrulama e-postası gönderilemedi.")
            raise VerificationEmailUnavailable()


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, uidb64, token):
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)

        except (
            TypeError,
            ValueError,
            OverflowError,
            User.DoesNotExist
        ):
            return Response(
                {"error": "Geçersiz doğrulama bağlantısı."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if user.is_active:
            return Response({
                "message": "Hesabın zaten doğrulanmış."
            })

        if default_token_generator.check_token(user, token):
            if is_closed(user):
                return Response({"error": CLOSED_ACCOUNT_MESSAGE},
                                status=status.HTTP_403_FORBIDDEN)

            user.is_active = True
            user.save(update_fields=["is_active"])

            return Response({
                "message": "E-posta doğrulandı. Hesabın artık aktif!"
            })

        return Response(
            {"error": "Doğrulama bağlantısı geçersiz veya süresi dolmuş."},
            status=status.HTTP_400_BAD_REQUEST
        )


class ResendVerificationView(APIView):
    """POST /api/users/resend-verification/  {"email": "..."}

    Doğrulama e-postası kaybolduysa ya da bağlantının süresi dolduysa yenisini
    gönderir. Yanıt her durumda aynıdır: e-postanın kayıtlı olup olmadığı
    dışarıya sızdırılmaz.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'resend_verification'

    MESSAGE = ("Bu e-postayla doğrulanmamış bir hesap varsa yeni doğrulama "
               "bağlantısı gönderildi. Gelen kutunu ve spam klasörünü kontrol et.")

    def post(self, request):
        email = request.data.get("email")
        if not isinstance(email, str) or not email.strip():
            return Response({"error": "E-posta zorunludur."},
                            status=status.HTTP_400_BAD_REQUEST)

        for user in User.objects.filter(email__iexact=email.strip(), is_active=False):
            if is_closed(user):
                continue  # yanıt aynı kalır; kapatılan hesaba bağlantı gitmez
            try:
                send_verification_email(user)
            except OSError:
                logger.exception("Doğrulama e-postası yeniden gönderilemedi.")
                raise VerificationEmailUnavailable({
                    "error": "Doğrulama e-postası şu an gönderilemedi. "
                             "Lütfen biraz sonra tekrar dene."
                })

        return Response({"message": self.MESSAGE})


class EmailLoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")

        if not email or not password:
            return Response(
                {"error": "E-posta ve şifre zorunludur."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not isinstance(email, str) or not isinstance(password, str):
            return Response(
                {"error": "E-posta ve şifre metin olarak gönderilmelidir."},
                status=status.HTTP_400_BAD_REQUEST
            )

        email = email.strip()

        # Eski/yönetici kayıtlarında aynı e-posta birden fazla kullanıcıda
        # olabilir; bu durumda şifresi eşleşen hesap seçilir (500 üretilmez).
        user = next(
            (
                candidate
                for candidate in User.objects.filter(email__iexact=email)
                if candidate.check_password(password)
            ),
            None
        )

        if user is None:
            # Kullanıcı bulunamadığında da parola hash'i hesaplanır; yanıt
            # süresi üzerinden e-posta kayıtlı mı sızdırılmasın.
            User().set_password(password)

            return Response(
                {"error": INVALID_LOGIN_MESSAGE},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if is_closed(user):
            return Response(
                {"error": CLOSED_ACCOUNT_MESSAGE, "code": "account_closed"},
                status=status.HTTP_403_FORBIDDEN
            )

        if not user.is_active:
            return Response(
                {"error": "Önce e-posta adresini doğrulamalısın."},
                status=status.HTTP_403_FORBIDDEN
            )

        token, created = Token.objects.get_or_create(user=user)
        update_last_login(None, user)

        return Response({
            "message": "Giriş başarılı!",
            "token": token.key,
            "user": UserProfileSerializer(
                user,
                context={'request': request}
            ).data
        }, status=status.HTTP_200_OK)


class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data,
            context={'request': request}
        )

        serializer.is_valid(raise_exception=True)

        request.user.set_password(
            serializer.validated_data['new_password']
        )

        request.user.save()

        # Eski giriş token'ını geçersiz kıl.
        Token.objects.filter(user=request.user).delete()

        return Response({
            "message": "Şifren başarıyla değiştirildi. Yeniden giriş yapmalısın."
        }, status=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Oturum kimlik doğrulamasıyla gelen (token'sız) kullanıcıda
        # `request.user.auth_token` hata verirdi; filter().delete() güvenlidir.
        Token.objects.filter(user=request.user).delete()

        return Response({
            "message": "Güvenli çıkış yapıldı."
        }, status=status.HTTP_200_OK)


class PublicProfileView(APIView):
    """GET /api/users/profiles/<username>/ — başka bir kullanıcının profili.

    Profiller üyelere açıktır (giriş ister). Yalnızca herkese açık bilgiler
    döner: e-posta, telefon ve favori listesi asla gösterilmez.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, username):
        user = get_object_or_404(User, username=username, is_active=True)
        profile = get_profile(user)

        photo = None
        if profile is not None and profile.profile_photo:
            photo = request.build_absolute_uri(profile.profile_photo.url)

        score_sum = sum(
            (F(name) for name, _ in SCORE_FIELDS[1:]), F(SCORE_FIELDS[0][0])
        )
        stats = Review.objects.filter(
            user=user, restaurant__is_active=True, is_removed=False
        ).aggregate(
            total=Count("id"),
            average=Avg(score_sum * 1.0 / len(SCORE_FIELDS)),
        )

        return Response({
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "profile_photo": photo,
            "date_joined": user.date_joined,
            "total_reviews": stats["total"],
            # Kullanıcının verdiği puanların ortalaması (yorum yoksa null).
            "average_score_given": (
                round(float(stats["average"]), 2)
                if stats["average"] is not None else None
            ),
            "is_me": user.pk == request.user.pk,
        })


class PublicProfileReviewsView(generics.ListAPIView):
    """GET /api/users/profiles/<username>/reviews/ — kullanıcının yorumları ve
    puanlamaları, en yeni önce (sayfalı)."""

    permission_classes = [IsAuthenticated]
    serializer_class = ReviewSerializer
    pagination_class = ReviewPagination

    def get_queryset(self):
        user = get_object_or_404(
            User, username=self.kwargs["username"], is_active=True
        )
        return public_reviews_of(user)


def public_reviews_of(user):
    return reviews_queryset().filter(user=user)
