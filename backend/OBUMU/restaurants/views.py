from django.db.models import Count
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated

from .filters import RestaurantFilters
from .models import Restaurant
from .pagination import RestaurantPagination
from .serializers import RestaurantSerializer


def restaurants_with_counts():
    """Aktif restoranlar + kaç kişinin favorilediği (favorites_count)."""
    return Restaurant.objects.filter(is_active=True).annotate(
        favorites_count=Count("favorites", distinct=True)
    )


def favorite_ids_for(user):
    """Giriş yapan kullanıcının favori restoran id'leri (is_favorite için)."""
    if not user.is_authenticated:
        return set()
    return set(user.favorites.values_list("restaurant_id", flat=True))


class ActiveRestaurantMixin:
    """Salt okunur; yalnızca aktif restoranlar görünür.

    Erişim kuralı (OBUMU kararları, madde 1): üye olmayanlar yalnızca ana
    sayfayı görür. Ana sayfadaki restoran kartları ve harita için liste ve
    yakındakiler herkese açıktır; detay, menü, fiyat ve yorumlar girişlidir.
    """

    permission_classes = [AllowAny]
    serializer_class = RestaurantSerializer

    def get_queryset(self):
        return restaurants_with_counts()

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["favorite_ids"] = favorite_ids_for(self.request.user)
        return context


class RestaurantListView(ActiveRestaurantMixin, generics.ListAPIView):
    """GET /api/restaurants/

    Parametreler: search, district, city, has_delivery, min_rating, ordering,
    lat + lon (+ radius, km), page, page_size.
    """

    pagination_class = RestaurantPagination
    require_location = False

    def filter_queryset(self, queryset):
        filters = RestaurantFilters.from_query_params(
            self.request.query_params,
            require_location=self.require_location,
        )
        return filters.apply(queryset)


class RestaurantNearbyView(RestaurantListView):
    """GET /api/restaurants/nearby/?lat=..&lon=..[&radius=km]

    Liste ile aynı filtreleri destekler; lat/lon zorunludur ve sonuçlar
    varsayılan olarak en yakından en uzağa sıralanır.
    """

    require_location = True


class RestaurantDetailView(ActiveRestaurantMixin, generics.RetrieveAPIView):
    """GET /api/restaurants/<id>/ (yalnızca giriş yapmış kullanıcılar)"""

    permission_classes = [IsAuthenticated]
