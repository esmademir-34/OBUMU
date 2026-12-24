"""KVKK: metin onayı, hesap silme ve "verilerimi indir" uçları.

POST /api/users/accept-terms/    {accept_terms: true} — güncel metin sürümünü onaylar.
POST /api/users/delete-account/  {password} — hesabı ve kişisel verileri siler.
GET  /api/users/my-data/         Kullanıcı hakkında tutulan her şey (JSON dosyası).
"""
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.authtoken.models import Token
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from business.models import BusinessApplication, RestaurantManager
from favorites.models import Favorite
from feedback.models import Feedback
from moderation.models import ReviewReport
from reviews.models import SCORE_FIELDS, Review
from stats.models import RestaurantClick

from .models import LegalConsent, terms_status
from .serializers import TERMS_REQUIRED_ERROR, get_profile


class AcceptTermsView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        version = settings.LEGAL_TERMS_VERSION
        if not version:
            raise ValidationError({"error": "Henüz yayınlanmış bir metin yok."})
        if not serializers.BooleanField().to_internal_value(
                request.data.get("accept_terms", False)):
            raise ValidationError({"accept_terms": [TERMS_REQUIRED_ERROR]})

        LegalConsent.objects.get_or_create(user=request.user, version=version)
        return Response({"terms": terms_status(request.user)})


class DeleteAccountView(APIView):
    """Şifre sorularak hesabı siler.

    Silinenler: hesap, profil ve fotoğrafı, yorumlar ve fotoğrafları (restoran
    puanları yeniden hesaplanır), favoriler, yorum şikâyetleri, işletme
    başvuruları ve işletme yetkileri, metin onayları. Sorun bildirimleri ve
    restoran tıklamaları kişiden ayrılır (bildirimdeki e-posta da silinir).
    İşlem kayıtlarında kullanıcı adı "Silinmiş kullanıcı" olur (audit/privacy.py).
    Yönetici hesapları buradan silinemez.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"  # şifre denemesi sınırı

    def post(self, request):
        user = request.user

        if user.is_staff or user.is_superuser:
            raise PermissionDenied(
                "Yönetici hesapları buradan silinemez. Önce yönetici yetkisini kaldırın."
            )

        password = request.data.get("password") or ""
        if not user.check_password(password):
            raise ValidationError({"password": ["Şifre hatalı."]})

        with transaction.atomic():
            Feedback.objects.filter(user=user).update(email="")
            profile = get_profile(user)
            if profile is not None and profile.profile_photo:
                storage = profile.profile_photo.storage
                name = profile.profile_photo.name
                transaction.on_commit(lambda: storage.delete(name))
            Token.objects.filter(user=user).delete()
            user.delete()

        return Response({"message": "Hesabın ve bilgilerin silindi."})


def _dt(value):
    return value.isoformat() if value else None


def _file(request, field):
    return request.build_absolute_uri(field.url) if field else None


class MyDataView(APIView):
    """Kullanıcı hakkında tutulan her şeyi tek JSON dosyasında verir."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        profile = get_profile(user)

        reviews = (Review.objects.filter(user=user)
                   .select_related("restaurant").prefetch_related("photos"))
        data = {
            "exported_at": _dt(timezone.now()),
            "account": {
                "username": user.username,
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "phone": profile.phone if profile else None,
                "profile_photo": _file(request, profile.profile_photo) if profile else None,
                "date_joined": _dt(user.date_joined),
                "last_login": _dt(user.last_login),
            },
            "consents": [
                {"version": c.version, "accepted_at": _dt(c.accepted_at)}
                for c in user.legal_consents.all()
            ],
            "reviews": [
                {
                    "id": r.id,
                    "restaurant": {"id": r.restaurant_id, "name": r.restaurant.name},
                    "comment": r.comment,
                    **{name: getattr(r, name) for name, _ in SCORE_FIELDS},
                    "is_removed": r.is_removed,
                    "photos": [_file(request, p.image) for p in r.photos.all()],
                    "created_at": _dt(r.created_at),
                    "updated_at": _dt(r.updated_at),
                }
                for r in reviews
            ],
            "favorites": [
                {"restaurant": {"id": f.restaurant_id, "name": f.restaurant.name},
                 "created_at": _dt(f.created_at)}
                for f in Favorite.objects.filter(user=user).select_related("restaurant")
            ],
            "review_reports": [
                {"review": rr.review_id, "reason": rr.reason, "note": rr.note,
                 "status": rr.status, "created_at": _dt(rr.created_at)}
                for rr in ReviewReport.objects.filter(reporter=user)
            ],
            "business_applications": [
                {"restaurant_name": a.restaurant_name,
                 "contact_first_name": a.contact_first_name,
                 "contact_last_name": a.contact_last_name,
                 "phone": a.phone, "email": a.email, "address": a.address,
                 "description": a.description, "status": a.status,
                 "created_at": _dt(a.created_at)}
                for a in BusinessApplication.objects.filter(applicant=user)
            ],
            "managed_restaurants": [
                {"restaurant": {"id": m.restaurant_id, "name": m.restaurant.name},
                 "is_active": m.is_active, "created_at": _dt(m.created_at)}
                for m in RestaurantManager.objects.filter(user=user).select_related("restaurant")
            ],
            "feedback": [
                {"category": f.category, "message": f.message, "email": f.email,
                 "page_url": f.page_url, "status": f.status, "created_at": _dt(f.created_at)}
                for f in Feedback.objects.filter(user=user)
            ],
            "restaurant_clicks": RestaurantClick.objects.filter(user=user).count(),
        }

        response = Response(data, status=status.HTTP_200_OK)
        response["Content-Disposition"] = 'attachment; filename="obumu-verilerim.json"'
        return response
