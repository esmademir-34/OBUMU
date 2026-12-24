"""Menü ve fiyat karşılaştırma API'leri (OBUMU kararları, madde 1 ve 4).

Hepsi herkese açıktır (ekip kararı, 22.12.2026: Google da görebilsin).
Pasif restoranların ve satışta olmayan ürünlerin kayıtları görünmez.
"""
from django.db.models import Count, Exists, F, IntegerField, OuterRef, Prefetch, Subquery
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from restaurants.filters import fold_text, turkish_key
from restaurants.models import Restaurant

from .models import Category, MenuItem, Product
from .serializers import (
    CategorySerializer,
    ComparisonItemSerializer,
    MenuItemSerializer,
    ProductSerializer,
)

# Gramajı belirtilmeyenler gramaj sıralamasında her iki yönde de sona gider.
COMPARE_ORDERING = {
    "price": ("price", "id"),
    "-price": ("-price", "id"),
    "grams": (F("grams").asc(nulls_last=True), "price", "id"),
    "-grams": (F("grams").desc(nulls_last=True), "price", "id"),
    "rating": ("restaurant__average_rating", "price", "id"),
    "-rating": ("-restaurant__average_rating", "price", "id"),
}


def parse_positive_int(params, name):
    raw = params.get(name)

    if raw is None or raw == "":
        return None

    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError({name: "Pozitif bir tam sayı olmalı."})

    if value <= 0:
        raise ValidationError({name: "Pozitif bir tam sayı olmalı."})

    return value


def visible_menu_items():
    from stats.models import RestaurantClick

    clicks = (
        RestaurantClick.objects.filter(restaurant=OuterRef("restaurant_id"))
        .order_by()
        .values("restaurant")
        .annotate(n=Count("pk"))
        .values("n")
    )
    return (
        MenuItem.objects.filter(is_available=True, restaurant__is_active=True)
        .select_related("product__category", "restaurant")
        .prefetch_related("product__includes")
        # Karşılaştırmada restoran kartı tıklanma sayısı gösterilir (madde 4).
        .annotate(
            restaurant_click_count=Coalesce(
                Subquery(clicks, output_field=IntegerField()), 0
            )
        )
    )


# Menüde yemeklerden sonra, bu sırayla en sona gelen türler (ekip kararı).
# fold_text ile karşılaştırılır: "İçecek", "Soğuk İçecekler", "Kahveler" de uyar.
DRINK_CATEGORY_WORDS = ("kahve", "icecek")


def menu_category_key(name):
    """Menüde tür sırası: önce yemekler (alfabetik), en sonda Kahve ve İçecek."""
    folded = fold_text(name)
    rank = 0
    for position, word in enumerate(DRINK_CATEGORY_WORDS, start=1):
        if any(part.startswith(word) for part in folded.split()):
            rank = position
    return rank, turkish_key(name)


def wants_in_menu(params):
    """?in_menu=1: yalnızca en az bir aktif restoranda satışta olan çeşitler."""
    return (params.get("in_menu") or "").strip().lower() in ("1", "true", "evet")


def products_in_menu(queryset):
    return queryset.filter(Exists(
        MenuItem.objects.filter(
            product=OuterRef("pk"), is_available=True, restaurant__is_active=True
        )
    ))


def apply_min_grams(queryset, params):
    """min_grams verilirse altındakiler ve gramajı belirtilmeyenler çıkarılır.

    Verilmezse gramajı belirtilmeyen ürünler de listede kalır (madde 4).
    """
    min_grams = parse_positive_int(params, "min_grams")

    if min_grams is not None:
        queryset = queryset.filter(grams__isnull=False, grams__gte=min_grams)

    return queryset


class CategoryListView(generics.ListAPIView):
    """GET /api/products/categories/?in_menu=1 — yemek türleri ve çeşitleri.

    in_menu=1: yalnızca menüde satışta olan çeşitler; çeşidi kalmayan tür gizlenir.
    """

    permission_classes = [AllowAny]

    serializer_class = CategorySerializer
    pagination_class = None

    def get_queryset(self):
        products = Product.objects.order_by("name")
        in_menu = wants_in_menu(self.request.query_params)
        if in_menu:
            products = products_in_menu(products)

        categories = Category.objects.prefetch_related(Prefetch("products", queryset=products))
        if in_menu:
            categories = [c for c in categories if c.products.all()]
        return sorted(categories, key=lambda c: turkish_key(c.name))


class ProductListView(generics.ListAPIView):
    """GET /api/products/?search=&category=<id>&in_menu=1 — karşılaştırılabilir çeşitler."""

    permission_classes = [AllowAny]

    serializer_class = ProductSerializer
    pagination_class = None

    def get_queryset(self):
        queryset = Product.objects.select_related("category")
        params = self.request.query_params

        if wants_in_menu(params):
            queryset = products_in_menu(queryset)

        category = parse_positive_int(params, "category")
        if category is not None:
            queryset = queryset.filter(category_id=category)

        tokens = fold_text(params.get("search", "")).split()
        if tokens:
            # Türkçe karakterden bağımsız arama (restoran aramasıyla aynı).
            ids = [
                pk
                for pk, name, category_name in queryset.values_list(
                    "pk", "name", "category__name"
                )
                if all(t in fold_text(f"{name} {category_name}") for t in tokens)
            ]
            queryset = queryset.filter(pk__in=ids)

        return sorted(
            queryset,
            key=lambda p: (turkish_key(p.category.name), turkish_key(p.name)),
        )


class ProductCompareView(APIView):
    """GET /api/products/<id>/compare/?min_grams=&ordering=

    Seçilen ürün çeşidinin farklı restoranlardaki fiyatları. Varsayılan
    sıralama en ucuzdan pahalıya. ordering: price, grams, rating (başına - ile ters).
    in_menus: bu çeşidi içeren menü çeşitlerinin satırları ("Menü olarak da
    var"), en ucuz önce; gramaj süzgeci bunlara uygulanmaz.
    """

    permission_classes = [AllowAny]

    def get(self, request, pk):
        product = get_object_or_404(
            Product.objects.select_related("category"), pk=pk
        )

        ordering = (request.query_params.get("ordering") or "price").strip()
        if ordering not in COMPARE_ORDERING:
            allowed = ", ".join(COMPARE_ORDERING)
            raise ValidationError({
                "ordering": f"Geçersiz sıralama. İzin verilenler: {allowed}"
            })

        items = apply_min_grams(
            visible_menu_items().filter(product=product), request.query_params
        )

        items = items.order_by(*COMPARE_ORDERING[ordering])

        in_menus = (
            visible_menu_items()
            .filter(product__includes=product)
            .exclude(product=product)
            .order_by("price", "id")
        )
        context = {"request": request}

        return Response({
            "product": ProductSerializer(product).data,
            "count": items.count(),
            "results": ComparisonItemSerializer(items, many=True, context=context).data,
            "in_menus": ComparisonItemSerializer(in_menus, many=True, context=context).data,
        })


class RestaurantMenuView(generics.ListAPIView):
    """GET /api/restaurants/<id>/menu/?min_grams=&category=<id>

    Yemek türüne göre alfabetik; kahve ve içecekler en sonda.
    """

    permission_classes = [AllowAny]

    serializer_class = MenuItemSerializer
    pagination_class = None

    def get_queryset(self):
        restaurant = get_object_or_404(
            Restaurant, pk=self.kwargs["pk"], is_active=True
        )
        params = self.request.query_params

        items = visible_menu_items().filter(restaurant=restaurant)

        category = parse_positive_int(params, "category")
        if category is not None:
            items = items.filter(product__category_id=category)

        return sorted(
            apply_min_grams(items, params),
            key=lambda i: (
                menu_category_key(i.product.category.name),
                turkish_key(i.product.name),
                i.price,
                i.id,
            ),
        )
