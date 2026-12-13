"""Kampanya ve sponsorluk API'leri (madde 10, 11)."""
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from business.views import managed_restaurant
from restaurants.filters import daily_mixed_order
from restaurants.serializers import RestaurantSerializer
from restaurants.views import favorite_ids_for, restaurants_with_counts

from .models import Campaign, Sponsorship
from .serializers import (
    CampaignSerializer,
    PublicCampaignSerializer,
    SponsorApplicationSerializer,
)

PARSERS = [JSONParser, MultiPartParser, FormParser]


# --- Herkese açık (ana sayfa) ---------------------------------------------
class LiveCampaignsView(APIView):
    """GET /api/campaigns/ — şu an yayında olan kampanyalar (giriş gerekmez).

    Onaylı, başlangıcı gelmiş, bitişi gelmemiş kampanyalar; süresi dolan
    kendiliğinden düşer.
    """

    permission_classes = [AllowAny]

    def get(self, request):
        campaigns = (Campaign.objects.filter(Campaign.live_q())
                     .select_related("restaurant").order_by("ends_at", "id"))
        return Response(PublicCampaignSerializer(
            campaigns, many=True, context={"request": request}).data)


class FeaturedRestaurantsView(APIView):
    """GET /api/restaurants/featured/ — Öne Çıkanlar: sponsorlu işletmeler.

    Her kayıtta is_sponsored=true vardır; frontend "Sponsorlu" etiketi gösterir.
    Sıra her gün karışır (hiçbir sponsor sürekli en üstte kalmaz).
    """

    permission_classes = [AllowAny]

    def get(self, request):
        restaurants = restaurants_with_counts().filter(
            sponsorship__is_active=True)
        now = timezone.localtime()
        ordered = daily_mixed_order(restaurants, now.date())
        context = {"request": request, "now": now,
                   "favorite_ids": favorite_ids_for(request.user)}
        return Response({
            "label": "Sponsorlu",
            "results": RestaurantSerializer(ordered, many=True, context=context).data,
        })


# --- İşletme paneli -------------------------------------------------------
class MyCampaignsView(APIView):
    """GET/POST /api/business/restaurants/<id>/campaigns/"""

    parser_classes = PARSERS

    def get(self, request, pk):
        restaurant = managed_restaurant(request.user, pk)
        campaigns = restaurant.campaigns.select_related("restaurant")
        return Response(CampaignSerializer(
            campaigns, many=True, context={"request": request}).data)

    def post(self, request, pk):
        restaurant = managed_restaurant(request.user, pk)
        serializer = CampaignSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save(restaurant=restaurant, created_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MyCampaignView(APIView):
    """DELETE /api/business/campaigns/<id>/ — onay bekleyen kampanyayı geri çek."""

    def delete(self, request, pk):
        campaign = get_object_or_404(Campaign, pk=pk)
        managed_restaurant(request.user, campaign.restaurant_id)
        if campaign.status != "pending":
            return Response(
                {"detail": "Yalnızca onay bekleyen kampanya geri çekilebilir."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        campaign.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MySponsorApplicationsView(APIView):
    """GET/POST /api/business/restaurants/<id>/sponsor-applications/

    GET yanıtında is_sponsored da vardır (form yerine "zaten sponsorsunuz" göstermek için).
    """

    def get(self, request, pk):
        restaurant = managed_restaurant(request.user, pk)
        return Response({
            "is_sponsored": Sponsorship.objects.filter(
                restaurant=restaurant, is_active=True).exists(),
            "results": SponsorApplicationSerializer(
                restaurant.sponsor_applications.all(), many=True).data,
        })

    def post(self, request, pk):
        restaurant = managed_restaurant(request.user, pk)
        if Sponsorship.objects.filter(restaurant=restaurant, is_active=True).exists():
            return Response({"detail": "Bu restoran zaten sponsorlu."},
                            status=status.HTTP_400_BAD_REQUEST)
        if restaurant.sponsor_applications.filter(status="pending").exists():
            return Response({"detail": "İncelenmeyi bekleyen bir başvurun zaten var."},
                            status=status.HTTP_400_BAD_REQUEST)
        serializer = SponsorApplicationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(restaurant=restaurant, created_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


__all__ = [
    "FeaturedRestaurantsView", "LiveCampaignsView", "MyCampaignView",
    "MyCampaignsView", "MySponsorApplicationsView",
]
