from rest_framework import serializers

from restaurants.filters import turkish_key

from .models import Category, MenuItem, Product

NO_GRAMS_TEXT = "Gramaj belirtilmemiş"


def _number(max_digits, decimal_places):
    # Restoran API'siyle aynı: Decimal JSON'da string değil sayı olarak gider.
    return serializers.DecimalField(
        max_digits=max_digits,
        decimal_places=decimal_places,
        coerce_to_string=False,
        read_only=True,
    )


class ProductSerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Product
        fields = ["id", "name", "category"]


class CategorySerializer(serializers.ModelSerializer):
    products = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "products"]

    def get_products(self, category):
        products = sorted(category.products.all(), key=lambda p: turkish_key(p.name))
        return [{"id": p.id, "name": p.name} for p in products]


class MenuItemProductSerializer(ProductSerializer):
    """Menü ürününün çeşidi; menü çeşidiyse içerdiği çeşitlerle."""

    includes = serializers.SerializerMethodField()

    class Meta(ProductSerializer.Meta):
        fields = ProductSerializer.Meta.fields + ["includes"]

    def get_includes(self, product):
        items = sorted(product.includes.all(), key=lambda p: turkish_key(p.name))
        return [{"id": p.id, "name": p.name} for p in items]


class MenuItemSerializer(serializers.ModelSerializer):
    """Restoranın menüsündeki bir ürün."""

    name = serializers.CharField(source="display_name", read_only=True)
    product = MenuItemProductSerializer(read_only=True)
    price = _number(10, 2)
    grams_display = serializers.SerializerMethodField()

    class Meta:
        model = MenuItem
        fields = [
            "id",
            "name",
            "product",
            "description",
            "price",
            "grams",
            "grams_display",
            "image",
        ]
        read_only_fields = fields

    def get_grams_display(self, item):
        return f"{item.grams} g" if item.grams else NO_GRAMS_TEXT


class ComparisonRestaurantSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    average_rating = _number(3, 2)
    total_reviews = serializers.IntegerField()
    has_delivery = serializers.BooleanField()


class ComparisonItemSerializer(MenuItemSerializer):
    """Fiyat karşılaştırmasında bir satır: menü ürünü + restoranı."""

    restaurant = ComparisonRestaurantSerializer(read_only=True)

    class Meta(MenuItemSerializer.Meta):
        fields = MenuItemSerializer.Meta.fields + ["restaurant"]
        read_only_fields = fields

    def to_representation(self, item):
        data = super().to_representation(item)
        data["restaurant"]["click_count"] = getattr(item, "restaurant_click_count", 0)
        return data
