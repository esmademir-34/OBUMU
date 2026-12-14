"""İşletme başvurusu ve işletme paneli API'leri (madde 8 ve 9).

Hepsi giriş ister. İşletme yalnızca yönetme yetkisi (RestaurantManager)
olan restoranı görebilir ve değiştirebilir. Değişiklikler hemen yayınlanır;
her biri yöneticilere bildirim olarak kaydedilir (ChangeRecord).
"""
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from products.models import MenuItem
from restaurants.models import MAX_GALLERY_PHOTOS, OpeningHour, Restaurant, RestaurantPhoto

from . import changes
from .models import BusinessApplication, ChangeRecord, RestaurantManager
from .serializers import (
    BusinessApplicationSerializer,
    BusinessMenuItemSerializer,
    BusinessRestaurantSerializer,
    GalleryPhotoSerializer,
    GalleryPhotoUpdateSerializer,
    HoursSerializer,
)

PARSERS = [JSONParser, MultiPartParser, FormParser]


def managed_restaurant(user, pk, *, lock=False):
    restaurant = get_object_or_404(
        Restaurant.objects.select_for_update() if lock else Restaurant, pk=pk
    )
    if not RestaurantManager.objects.filter(
        user=user, restaurant=restaurant, is_active=True
    ).exists():
        raise PermissionDenied("Bu restoranı yönetme yetkin yok.")
    return restaurant


# --- Başvuru ---------------------------------------------------------------
class ApplicationListCreateView(generics.ListCreateAPIView):
    """GET  /api/business/applications/ — kendi başvurularım
    POST /api/business/applications/ — yeni başvuru (bekleyen varken açılamaz)"""

    serializer_class = BusinessApplicationSerializer
    pagination_class = None

    def get_queryset(self):
        return BusinessApplication.objects.filter(applicant=self.request.user)

    def perform_create(self, serializer):
        if BusinessApplication.objects.filter(
            applicant=self.request.user, status=BusinessApplication.STATUS_PENDING
        ).exists():
            raise ValidationError(
                {"detail": "İncelenmeyi bekleyen bir başvurun zaten var."}
            )
        serializer.save(applicant=self.request.user)


# --- Panel: restoran bilgileri ---------------------------------------------
class MyRestaurantsView(generics.ListAPIView):
    """GET /api/business/restaurants/ — yönettiğim restoranlar
    (boşsa kullanıcı işletme hesabı değildir)."""

    serializer_class = BusinessRestaurantSerializer
    pagination_class = None

    def get_queryset(self):
        return Restaurant.objects.filter(
            managers__user=self.request.user, managers__is_active=True
        ).order_by("name")


class MyRestaurantDetailView(APIView):
    """GET/PATCH /api/business/restaurants/<id>/"""

    parser_classes = PARSERS

    def get(self, request, pk):
        restaurant = managed_restaurant(request.user, pk)
        return Response(
            BusinessRestaurantSerializer(restaurant, context={"request": request}).data
        )

    @transaction.atomic
    def patch(self, request, pk):
        restaurant = managed_restaurant(request.user, pk, lock=True)
        before = changes.snapshot(restaurant, changes.RESTAURANT_FIELDS)

        serializer = BusinessRestaurantSerializer(
            restaurant, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        restaurant.refresh_from_db()
        changes.record(
            restaurant, request.user, ChangeRecord.TARGET_RESTAURANT, "update",
            changes.diff(before, changes.snapshot(restaurant, changes.RESTAURANT_FIELDS)),
            target_id=restaurant.pk,
        )
        return Response(
            BusinessRestaurantSerializer(restaurant, context={"request": request}).data
        )


class MyRestaurantHoursView(APIView):
    """PUT /api/business/restaurants/<id>/hours/ — haftalık saatlerin tamamı.

    Gövde: {"hours": [{"weekday": 0, "opens": "09:00", "closes": "22:00"}, ...]}
    Gönderilmeyen gün kapalı sayılır.
    """

    @transaction.atomic
    def put(self, request, pk):
        restaurant = managed_restaurant(request.user, pk, lock=True)
        serializer = HoursSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        before = changes.hours_snapshot(restaurant)
        restaurant.hours.all().delete()
        OpeningHour.objects.bulk_create(
            OpeningHour(restaurant=restaurant, **period)
            for period in serializer.validated_data["hours"]
        )
        after = changes.hours_snapshot(restaurant)

        if before != after:
            changes.record(
                restaurant, request.user, ChangeRecord.TARGET_HOURS, "update",
                {"hours": {"old": before, "new": after}}, target_id=restaurant.pk,
            )

        return Response({"hours": HoursSerializer.represent(restaurant)})


# --- Panel: menü -----------------------------------------------------------
class MyMenuView(APIView):
    """GET  /api/business/restaurants/<id>/menu/ — satışta olmayanlar dahil
    POST /api/business/restaurants/<id>/menu/ — ürün ekle"""

    parser_classes = PARSERS

    def get(self, request, pk):
        restaurant = managed_restaurant(request.user, pk)
        items = restaurant.menu_items.select_related("product").order_by(
            "product__name", "price", "id"
        )
        return Response(BusinessMenuItemSerializer(
            items, many=True, context={"request": request}
        ).data)

    @transaction.atomic
    def post(self, request, pk):
        restaurant = managed_restaurant(request.user, pk)
        serializer = BusinessMenuItemSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        item = serializer.save(restaurant=restaurant)

        changes.record(
            restaurant, request.user, ChangeRecord.TARGET_MENU_ITEM, "create",
            changes.diff({}, changes.snapshot(item, changes.MENU_ITEM_FIELDS)),
            target_id=item.pk,
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MyMenuItemView(APIView):
    """PATCH/DELETE /api/business/menu-items/<id>/ — fiyat değiştir, düzenle, sil."""

    parser_classes = PARSERS

    def _item(self, request, pk):
        item = get_object_or_404(MenuItem.objects.select_for_update(), pk=pk)
        managed_restaurant(request.user, item.restaurant_id)
        return item

    @transaction.atomic
    def patch(self, request, pk):
        item = self._item(request, pk)
        before = changes.snapshot(item, changes.MENU_ITEM_FIELDS)

        serializer = BusinessMenuItemSerializer(
            item, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        item.refresh_from_db()
        changes.record(
            item.restaurant, request.user, ChangeRecord.TARGET_MENU_ITEM, "update",
            changes.diff(before, changes.snapshot(item, changes.MENU_ITEM_FIELDS)),
            target_id=item.pk,
        )
        return Response(serializer.data)

    @transaction.atomic
    def delete(self, request, pk):
        item = self._item(request, pk)
        before = changes.snapshot(item, changes.MENU_ITEM_FIELDS)
        restaurant, item_id = item.restaurant, item.pk
        # Fotoğraf dosyası silinmez: yönetici silmeyi geri alabilsin.
        item.delete()

        changes.record(
            restaurant, request.user, ChangeRecord.TARGET_MENU_ITEM, "delete",
            {name: {"old": value, "new": None} for name, value in before.items()},
            target_id=item_id,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


# --- Panel: galeri ---------------------------------------------------------
class MyGalleryView(APIView):
    """GET  /api/business/restaurants/<id>/photos/ — galeri
    POST /api/business/restaurants/<id>/photos/ — fotoğraf ekle (multipart: image, caption, order)"""

    parser_classes = [MultiPartParser, FormParser]

    def get(self, request, pk):
        restaurant = managed_restaurant(request.user, pk)
        return Response(GalleryPhotoSerializer(
            restaurant.photos.all(), many=True, context={"request": request}
        ).data)

    @transaction.atomic
    def post(self, request, pk):
        restaurant = managed_restaurant(request.user, pk, lock=True)
        if restaurant.photos.count() >= MAX_GALLERY_PHOTOS:
            raise ValidationError(
                {"detail": f"Galeride en fazla {MAX_GALLERY_PHOTOS} fotoğraf olabilir."}
            )
        serializer = GalleryPhotoSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        photo = serializer.save(restaurant=restaurant)

        changes.record(
            restaurant, request.user, ChangeRecord.TARGET_PHOTO, "create",
            changes.diff({}, changes.snapshot(photo, changes.PHOTO_FIELDS)),
            target_id=photo.pk,
        )
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class MyGalleryPhotoView(APIView):
    """PATCH/DELETE /api/business/photos/<id>/ — açıklama/sıra değiştir, sil."""

    def _photo(self, request, pk):
        photo = get_object_or_404(RestaurantPhoto.objects.select_for_update(), pk=pk)
        managed_restaurant(request.user, photo.restaurant_id)
        return photo

    @transaction.atomic
    def patch(self, request, pk):
        photo = self._photo(request, pk)
        before = changes.snapshot(photo, changes.PHOTO_FIELDS)
        serializer = GalleryPhotoUpdateSerializer(
            photo, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        photo.refresh_from_db()
        changes.record(
            photo.restaurant, request.user, ChangeRecord.TARGET_PHOTO, "update",
            changes.diff(before, changes.snapshot(photo, changes.PHOTO_FIELDS)),
            target_id=photo.pk,
        )
        return Response(serializer.data)

    @transaction.atomic
    def delete(self, request, pk):
        photo = self._photo(request, pk)
        before = changes.snapshot(photo, changes.PHOTO_FIELDS)
        restaurant, photo_id = photo.restaurant, photo.pk
        # Dosya silinmez: yönetici silmeyi geri alabilsin.
        photo.delete()

        changes.record(
            restaurant, request.user, ChangeRecord.TARGET_PHOTO, "delete",
            {name: {"old": value, "new": None} for name, value in before.items()},
            target_id=photo_id,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)
