"""Favori API'leri — hepsi giriş ister; herkes yalnızca kendi listesini görür."""
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from restaurants.models import Restaurant
from restaurants.pagination import RestaurantPagination
from restaurants.serializers import RestaurantSerializer
from restaurants.views import restaurants_with_counts

from .models import Favorite


class MyFavoritesView(generics.ListAPIView):
    """GET /api/favorites/ — giriş yapan kullanıcının favori restoranları,
    en son eklenen önce."""

    serializer_class = RestaurantSerializer
    pagination_class = RestaurantPagination

    def get_queryset(self):
        return (
            restaurants_with_counts()
            .filter(favorites__user=self.request.user)
            .order_by("-favorites__created_at", "-id")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["all_favorite"] = True  # bu listedeki her restoran favori
        return context


class RestaurantFavoriteView(APIView):
    """PUT /api/restaurants/<id>/favorite/    → favorilere ekle (tekrar ekleme zararsız)
    DELETE /api/restaurants/<id>/favorite/ → favorilerden çıkar (zaten yoksa da 200)

    Yanıt: {restaurant, is_favorite, favorites_count}
    """

    def _response(self, restaurant, is_favorite, status_code):
        return Response(
            {
                "restaurant": restaurant.pk,
                "is_favorite": is_favorite,
                "favorites_count": restaurant.favorites.count(),
            },
            status=status_code,
        )

    def put(self, request, pk):
        restaurant = get_object_or_404(Restaurant, pk=pk, is_active=True)

        try:
            with transaction.atomic():
                _, created = Favorite.objects.get_or_create(
                    user=request.user, restaurant=restaurant
                )
        except IntegrityError:  # aynı anda iki istek
            created = False

        return self._response(
            restaurant, True, status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )

    def delete(self, request, pk):
        restaurant = get_object_or_404(Restaurant, pk=pk)
        Favorite.objects.filter(user=request.user, restaurant=restaurant).delete()
        return self._response(restaurant, False, status.HTTP_200_OK)
