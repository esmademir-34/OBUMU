"""Yorum ve puan API'leri (madde 5). Okumak herkese açık; yazmak, düzenlemek
ve silmek giriş ister (ekip kararı, 22.12.2026)."""
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Avg
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from restaurants.models import Restaurant

from .models import SCORE_FIELDS, Review
from .serializers import ReviewSerializer

PARSERS = [JSONParser, MultiPartParser, FormParser]


class ReviewPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50


class IsOwnerOrReadOnly(permissions.BasePermission):
    message = "Yalnızca kendi yorumunu düzenleyebilir veya silebilirsin."

    def has_object_permission(self, request, view, obj):
        return request.method in permissions.SAFE_METHODS or obj.user_id == request.user.id


def reviews_queryset():
    return (
        Review.objects.filter(restaurant__is_active=True, is_removed=False)
        .select_related("user__profile", "restaurant")
        .prefetch_related("photos")
    )


def active_restaurant(pk):
    return get_object_or_404(Restaurant, pk=pk, is_active=True)


class RestaurantReviewListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/restaurants/<id>/reviews/ — en yeni yorum önce."""

    serializer_class = ReviewSerializer
    pagination_class = ReviewPagination
    parser_classes = PARSERS
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        restaurant = active_restaurant(self.kwargs["pk"])
        return reviews_queryset().filter(restaurant=restaurant)

    def perform_create(self, serializer):
        serializer.save(
            user=self.request.user, restaurant=active_restaurant(self.kwargs["pk"])
        )


class ReviewDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PATCH/DELETE /api/reviews/<id>/ — düzenleme/silme yalnızca sahibine."""

    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    parser_classes = PARSERS
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return reviews_queryset()


class RestaurantRatingSummaryView(APIView):
    """GET /api/restaurants/<id>/ratings/ — genel puan + kategori ortalamaları."""

    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        restaurant = active_restaurant(pk)
        averages = Review.objects.filter(restaurant=restaurant, is_removed=False).aggregate(
            **{name: Avg(name) for name, _ in SCORE_FIELDS}
        )

        def rounded(value):
            if value is None:
                return None
            return float(Decimal(str(value)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            ))

        return Response({
            "restaurant": {"id": restaurant.id, "name": restaurant.name},
            "average_rating": float(restaurant.average_rating),
            "total_reviews": restaurant.total_reviews,
            "categories": [
                {"key": name, "label": label, "average": rounded(averages[name])}
                for name, label in SCORE_FIELDS
            ],
        })
