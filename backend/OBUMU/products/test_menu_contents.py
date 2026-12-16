from decimal import Decimal
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from rest_framework.test import APITestCase

from restaurants.models import Restaurant

from .models import Category, MenuItem, Product


class MenuContentsTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(User.objects.create_user("u", "u@example.com", "x"))
        tantuni = Category.objects.create(name="Tantuni")
        drink = Category.objects.create(name="İçecek")
        menu = Category.objects.create(name="Menü")
        self.tavuk = Product.objects.create(category=tantuni, name="Tavuk Tantuni")
        self.et = Product.objects.create(category=tantuni, name="Et Tantuni")
        self.ayran = Product.objects.create(category=drink, name="Ayran")
        self.combo = Product.objects.create(category=menu, name="Tavuk Tantuni + Ayran")
        self.combo.includes.add(self.tavuk, self.ayran)

        self.a = Restaurant.objects.create(name="A", address="a")
        self.b = Restaurant.objects.create(name="B", address="a")
        passive = Restaurant.objects.create(name="Pasif", address="a", is_active=False)
        MenuItem.objects.create(restaurant=self.a, product=self.tavuk, price=Decimal("120"))
        self.menu_b = MenuItem.objects.create(restaurant=self.b, product=self.combo,
                                              price=Decimal("150"))
        MenuItem.objects.create(restaurant=self.a, product=self.combo, price=Decimal("140"),
                                is_available=False)
        MenuItem.objects.create(restaurant=passive, product=self.combo, price=Decimal("90"))

    def test_compare_lists_menus_containing_product(self):
        data = self.client.get(f"/api/products/{self.tavuk.pk}/compare/").json()

        self.assertEqual([r["restaurant"]["name"] for r in data["results"]], ["A"])
        self.assertEqual(len(data["in_menus"]), 1)  # satışta olmayan ve pasif gizli
        row = data["in_menus"][0]
        self.assertEqual((row["id"], row["restaurant"]["name"]), (self.menu_b.pk, "B"))
        self.assertEqual([p["name"] for p in row["product"]["includes"]],
                         ["Ayran", "Tavuk Tantuni"])

    def test_product_not_in_any_menu(self):
        data = self.client.get(f"/api/products/{self.et.pk}/compare/").json()
        self.assertEqual(data["in_menus"], [])

    def test_restaurant_menu_shows_includes(self):
        menu = self.client.get(f"/api/restaurants/{self.b.pk}/menu/").json()
        self.assertEqual([p["id"] for p in menu[0]["product"]["includes"]],
                         [self.ayran.pk, self.tavuk.pk])

    def test_admin_can_set_contents_but_not_self(self):
        admin = User.objects.create_superuser("y", "y@example.com", "x")
        self.client.force_login(admin)
        response = self.client.post(f"/admin/products/product/{self.combo.pk}/change/", {
            "category": self.combo.category_id, "name": self.combo.name,
            "includes": [self.et.pk, self.combo.pk],
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(list(self.combo.includes.all()), [self.et])
        self.assertContains(self.client.get("/admin/products/product/"), "Et Tantuni")


class SuggestMenuContentsTests(APITestCase):
    def setUp(self):
        tantuni = Category.objects.create(name="Tantuni")
        drink = Category.objects.create(name="İçecek")
        menu = Category.objects.create(name="Menü")
        self.tantuni = Product.objects.create(category=tantuni, name="Tantuni")
        self.tavuk = Product.objects.create(category=tantuni, name="Tavuk Tantuni")
        self.ayran = Product.objects.create(category=drink, name="Ayran")
        self.combo = Product.objects.create(category=menu, name="TAVUK TANTUNİ + Ayran")
        self.kids = Product.objects.create(category=menu, name="Çocuk Menüsü")

    def run_command(self, *args):
        out = StringIO()
        call_command("suggest_menu_contents", *args, stdout=out)
        return out.getvalue()

    def test_dry_run_writes_nothing(self):
        output = self.run_command()
        self.assertIn("TAVUK TANTUNİ + Ayran → Tavuk Tantuni, Ayran", output)
        self.assertIn("DRY-RUN", output)
        self.assertFalse(self.combo.includes.exists())

    def test_apply_adds_longest_matches_and_is_repeatable(self):
        self.run_command("--apply")
        self.assertEqual(set(self.combo.includes.all()), {self.tavuk, self.ayran})
        self.assertFalse(self.kids.includes.exists())
        self.assertIn("0 öneri", self.run_command("--apply"))
