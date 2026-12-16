"""Ürün kataloğu ve restoran menüleri (OBUMU kararları, madde 4).

Yapı:
    Category   "Döner"                      (yemek türü)
    Product    "Tavuk Döner", "Et Döner"    (karşılaştırılabilir çeşit)
    MenuItem   Restoran X'te Tavuk Döner, 150 g, 120 TL

Fiyat karşılaştırması Product üzerinden yapılır: aynı çeşidin farklı
restoranlardaki MenuItem kayıtları yan yana getirilir. Açelya'nın Neon'daki
`menu_items` tablosu (item_name, description, price, image_url) MenuItem'ın
temelidir; gramaj ve çeşit bilgisi kararlar belgesine göre eklendi.
"""
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from restaurants.models import Restaurant


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Ad")

    class Meta:
        verbose_name = "Yemek türü"
        verbose_name_plural = "Yemek türleri"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(models.Model):
    """Restoranlar arasında karşılaştırılabilen ürün çeşidi."""

    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
        verbose_name="Yemek türü",
    )
    name = models.CharField(max_length=150, unique=True, verbose_name="Çeşit adı")
    # Menü çeşitleri için: menünün içinde gelen çeşitler ("Tavuk Tantuni + Ayran"
    # → Tavuk Tantuni, Ayran). Karşılaştırmada "Menü olarak da var" bundan gelir.
    includes = models.ManyToManyField(
        "self",
        symmetrical=False,
        blank=True,
        related_name="included_in",
        verbose_name="İçerdiği çeşitler",
        help_text="Yalnızca menü çeşitleri için: menüde gelen çeşitleri seçin.",
    )

    class Meta:
        verbose_name = "Ürün çeşidi"
        verbose_name_plural = "Ürün çeşitleri"
        ordering = ["category__name", "name"]

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    """Bir restoranın menüsündeki ürün: fiyat ve (varsa) gramaj."""

    restaurant = models.ForeignKey(
        Restaurant,
        on_delete=models.CASCADE,
        related_name="menu_items",
        verbose_name="Restoran",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="menu_items",
        verbose_name="Ürün çeşidi",
    )
    # Restoranın menüde kullandığı ad ("Dürüm Tavuk Döner" gibi). Boşsa
    # ürün çeşidinin adı gösterilir.
    name = models.CharField(
        max_length=150, blank=True, verbose_name="Menüdeki adı"
    )
    description = models.TextField(blank=True, null=True, verbose_name="Açıklama")
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Fiyat (TL)",
    )
    # Boş = "Gramaj belirtilmemiş".
    grams = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1)],
        verbose_name="Gramaj (g)",
    )
    image = models.ImageField(
        upload_to="menu_items/", blank=True, null=True, verbose_name="Fotoğraf"
    )
    is_available = models.BooleanField(default=True, verbose_name="Satışta mı?")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Menü ürünü"
        verbose_name_plural = "Menü ürünleri"
        ordering = ["restaurant__name", "product__name", "price", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gt=0), name="menuitem_price_positive"
            ),
            models.CheckConstraint(
                condition=models.Q(grams__isnull=True) | models.Q(grams__gt=0),
                name="menuitem_grams_positive",
            ),
        ]

    @property
    def display_name(self):
        return self.name or self.product.name

    def __str__(self):
        return f"{self.restaurant.name} – {self.display_name}"
