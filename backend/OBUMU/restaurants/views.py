from django.db.models import (
    Count, DecimalField, Exists, IntegerField, Min, OuterRef, Subquery,
)
from django.db.models.functions import Coalesce
from django.utils import timezone
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated

from .filters import RestaurantFilters
from .models import Restaurant
from .pagination import RestaurantPagination
from .serializers import RestaurantSerializer


def count_of(model, field="restaurant"):
    """Restorana bağlı kayıt sayısı (alt sorgu; JOIN çarpması olmaz)."""
    rows = (
        model.objects.filter(**{field: OuterRef("pk")})
        .order_by()
        .values(field)
        .annotate(n=Count("pk"))
        .values("n")
    )
    return Coalesce(Subquery(rows, output_field=IntegerField()), 0)


def starting_price():
    """Kart için "...TL'den başlayan": satıştaki en ucuz menü ürünü (yoksa None)."""
    from products.models import MenuItem

    rows = (
        MenuItem.objects.filter(restaurant=OuterRef("pk"), is_available=True)
        .order_by()
        .values("restaurant")
        .annotate(low=Min("price"))
        .values("low")
    )
    return Subquery(rows, output_field=DecimalField(max_digits=10, decimal_places=2))


def restaurants_with_counts():
    """Aktif restoranlar + favorites_count, click_count; saatler önceden yüklü."""
    from favorites.models import Favorite
    from promotions.models import Sponsorship
    from stats.models import RestaurantClick

    return (
        Restaurant.objects.filter(is_active=True)
        .annotate(
            favorites_count=count_of(Favorite),
            click_count=count_of(RestaurantClick),
            starting_price=starting_price(),
            # "Sponsorlu" etiketi için; sıralamaya ve puana etkisi yoktur (madde 11).
            is_sponsored=Exists(Sponsorship.objects.filter(
                restaurant=OuterRef("pk"), is_active=True)),
        )
        .prefetch_related("hours")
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
        context["now"] = timezone.localtime()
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

    def get_queryset(self):
        return super().get_queryset().prefetch_related("photos")

    def get_serializer_context(self):
        # Galeri yalnızca detayda verilir (listede kartlar hafif kalsın).
        return {**super().get_serializer_context(), "with_gallery": True}
