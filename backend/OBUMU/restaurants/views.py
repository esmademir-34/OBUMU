from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated

from .filters import RestaurantFilters
from .models import Restaurant
from .pagination import RestaurantPagination
from .serializers import RestaurantSerializer


class ActiveRestaurantMixin:
    """Salt okunur; yalnızca aktif restoranlar görünür.

    Erişim kuralı (OBUMU kararları, madde 1): üye olmayanlar yalnızca ana
    sayfayı görür. Ana sayfadaki restoran kartları ve harita için liste ve
    yakındakiler herkese açıktır; detay, menü, fiyat ve yorumlar girişlidir.
    """

    permission_classes = [AllowAny]
    serializer_class = RestaurantSerializer

    def get_queryset(self):
        return Restaurant.objects.filter(is_active=True)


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
