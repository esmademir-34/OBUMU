"""Menü çeşitlerinin "içerdiği çeşitler" alanını adlarından önerir.

Menü çeşidi: yemek türünün adında "menü" geçen ya da kendi adında "+" veya
"menü" geçen çeşit. Adında başka bir çeşidin adı tam kelime olarak geçiyorsa o
çeşit önerilir ("Tavuk Tantuni + Ayran" → Tavuk Tantuni, Ayran). Daha uzun bir
eşleşmenin parçası olan kısa ad önerilmez (Tavuk Tantuni varken Tantuni gibi).
Yalnızca EKLER; elle girilmiş içerikleri silmez. Tekrar çalıştırmak zararsızdır.
Öneriler yönetici panelinden kontrol edilmeli.

    python manage.py suggest_menu_contents           # DRY-RUN
    python manage.py suggest_menu_contents --apply
"""
import re

from django.core.management.base import BaseCommand
from django.db import transaction

from products.models import Product
from restaurants.filters import fold_text


def is_menu(product):
    name = fold_text(product.name)
    return "menu" in fold_text(product.category.name) or "+" in name or "menu" in name


def suggest(menu, candidates):
    text = fold_text(menu.name)
    found = []
    for product in candidates:
        key = fold_text(product.name).strip()
        if key and re.search(rf"(?<!\w){re.escape(key)}(?!\w)", text):
            found.append((key, product))
    keys = [k for k, _ in found]
    return [p for k, p in found
            if not any(k != other and k in other for other in keys)]


class Command(BaseCommand):
    help = "Menü çeşitlerinin içerdiği çeşitleri adlarından önerir."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Veritabanına yaz.")

    def handle(self, *args, **options):
        products = list(Product.objects.select_related("category")
                        .prefetch_related("includes"))
        menus = [p for p in products if is_menu(p)]
        candidates = [p for p in products if not is_menu(p)]

        added = 0
        with transaction.atomic():
            for menu in sorted(menus, key=lambda p: p.name):
                current = {p.pk for p in menu.includes.all()}
                new = [p for p in suggest(menu, candidates) if p.pk not in current]
                if not new:
                    continue
                added += len(new)
                self.stdout.write(f"  #{menu.pk} {menu.name} → "
                                  + ", ".join(p.name for p in new))
                if options["apply"]:
                    menu.includes.add(*new)

        self.stdout.write(f"{len(menus)} menü çeşidi, {added} öneri.")
        if options["apply"]:
            self.stdout.write(self.style.SUCCESS("Eklendi."))
        else:
            self.stdout.write(self.style.WARNING(
                "DRY-RUN: veritabanına yazılmadı. Uygulamak için --apply ekle."))
