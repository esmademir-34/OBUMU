"""İstatistik API'leri (madde 12).

Kayıt uçları (ziyaret, tıklama) herkese açıktır: ana sayfa kartlarına
girişsiz kullanıcılar da tıklar. Oran sınırı kötüye kullanımı engeller.
Dört toplam sayı (GET /api/stats/) ekip kararıyla herkese açıktır: ana sayfada
misafirler de görür, kişisel bilgi içermez. Restoran bazında tıklama listesi
yalnızca giriş yapmış kullanıcılara açıktır.
"""
import re

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from promotions.models import Sponsorship
from restaurants.models import Restaurant
from restaurants.views import restaurants_with_counts

from .models import RestaurantClick, SiteVisit

VISITOR_ID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


class TrackingView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "tracking"


class SiteVisitView(TrackingView):
    """POST /api/stats/visit/ {visitor_id?} — site ziyaretini kaydeder.

    visitor_id: tarayıcıda (localStorage) saklanan rastgele kimlik, 8–64
    karakter (harf, rakam, - _). Aynı kimlik aynı gün bir kez sayılır.
    """

    def post(self, request):
        visitor_id = str(request.data.get("visitor_id") or "").strip()

        if visitor_id and not VISITOR_ID.match(visitor_id):
            raise ValidationError({
                "visitor_id": "8–64 karakter; yalnızca harf, rakam, - ve _."
            })

        today = timezone.localdate()

        if visitor_id:
            try:
                with transaction.atomic():
                    _, counted = SiteVisit.objects.get_or_create(
                        visitor_id=visitor_id, date=today
                    )
            except IntegrityError:  # aynı anda iki istek
                counted = False
        else:
            SiteVisit.objects.create(date=today)
            counted = True

        return Response(
            {"counted": counted},
            status=status.HTTP_201_CREATED if counted else status.HTTP_200_OK,
        )


class RestaurantClickView(TrackingView):
    """POST /api/restaurants/<id>/click/ — restoran kartı tıklamasını kaydeder."""

    def post(self, request, pk):
        restaurant = get_object_or_404(Restaurant, pk=pk, is_active=True)
        RestaurantClick.objects.create(
            restaurant=restaurant,
            user=request.user if request.user.is_authenticated else None,
        )
        return Response(
            {"restaurant": restaurant.pk, "click_count": restaurant.clicks.count()},
            status=status.HTTP_201_CREATED,
        )


class StatsSummaryView(APIView):
    """GET /api/stats/ — dört ana istatistik (herkese açık, ana sayfa için)."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            "total_site_visits": SiteVisit.objects.count(),
            "total_restaurant_clicks": RestaurantClick.objects.count(),
            # Aktif olsun olmasın bütün kayıtlı hesaplar (madde 12).
            "total_registered_users": User.objects.count(),
            # Sponsor sistemi (4. aşama) henüz yok: sayı uydurulmaz.
            # Gerçek kayıtlardan: aktif sponsorluğu olan aktif restoranlar.
            "sponsored_restaurants": Sponsorship.objects.filter(
                is_active=True, restaurant__is_active=True
            ).count(),
        })


class RestaurantClickStatsView(APIView):
    """GET /api/stats/restaurants/ — restoran bazında tıklanma sayıları,
    en çok tıklanandan aza (giriş ister)."""

    def get(self, request):
        restaurants = restaurants_with_counts().order_by("-click_count", "name", "id")
        return Response([
            {"id": r.id, "name": r.name, "click_count": r.click_count}
            for r in restaurants
        ])
