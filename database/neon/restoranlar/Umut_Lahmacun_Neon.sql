-- =====================================================================
-- OBUMU - Umut Lahmacun Fırını menüsü (restaurant_id = 28) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 11 kalem. Kaynak: işletmeden gelen mesajlar (13.12.2026). Lahmacunlar adetli paket fiyatı olduğu için ayrı ürün. Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 28 AND name = 'Umut Lahmacun Fırını') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 28 Umut Lahmacun Fırını değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 28) THEN
        RAISE EXCEPTION 'Umut Lahmacun Fırını için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Lahmacun (6 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Lahmacun 6 adet'),
        (2, 'Urfa Lahmacun (3 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Urfa Lahmacun 3 adet'),
        (3, 'Antep Usulü Lahmacun (3 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Antep Usulü Lahmacun 3 adet'),
        (4, 'Kaşarlı Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (5, 'Kıymalı Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (6, 'Kıymalı Kaşarlı Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (7, 'Kaşarlı Sucuklu Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (8, 'Kıymalı Yumurtalı Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (9, 'Sucuklu Yumurtalı Pide', 'Pide', 200::numeric, NULL::integer, 'Sucuklu Yumurta'),
        (10, 'Sade Sucuklu Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (11, 'Karışık Pide', 'Pide', 250::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p  ON p.name = v.product_name
    JOIN products_category c ON c.id = p.category_id
    WHERE c.name <> v.category;
    IF hatali IS NOT NULL THEN
        RAISE EXCEPTION 'Kategori uyuşmazlığı: %', hatali;
    END IF;

    -- 4) Eksik kategoriler
    INSERT INTO products_category (name)
    SELECT DISTINCT v.category
    FROM (VALUES
        (1, 'Lahmacun (6 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Lahmacun 6 adet'),
        (2, 'Urfa Lahmacun (3 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Urfa Lahmacun 3 adet'),
        (3, 'Antep Usulü Lahmacun (3 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Antep Usulü Lahmacun 3 adet'),
        (4, 'Kaşarlı Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (5, 'Kıymalı Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (6, 'Kıymalı Kaşarlı Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (7, 'Kaşarlı Sucuklu Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (8, 'Kıymalı Yumurtalı Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (9, 'Sucuklu Yumurtalı Pide', 'Pide', 200::numeric, NULL::integer, 'Sucuklu Yumurta'),
        (10, 'Sade Sucuklu Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (11, 'Karışık Pide', 'Pide', 250::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Lahmacun (6 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Lahmacun 6 adet'),
        (2, 'Urfa Lahmacun (3 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Urfa Lahmacun 3 adet'),
        (3, 'Antep Usulü Lahmacun (3 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Antep Usulü Lahmacun 3 adet'),
        (4, 'Kaşarlı Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (5, 'Kıymalı Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (6, 'Kıymalı Kaşarlı Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (7, 'Kaşarlı Sucuklu Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (8, 'Kıymalı Yumurtalı Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (9, 'Sucuklu Yumurtalı Pide', 'Pide', 200::numeric, NULL::integer, 'Sucuklu Yumurta'),
        (10, 'Sade Sucuklu Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (11, 'Karışık Pide', 'Pide', 250::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 28, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Lahmacun (6 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Lahmacun 6 adet'),
        (2, 'Urfa Lahmacun (3 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Urfa Lahmacun 3 adet'),
        (3, 'Antep Usulü Lahmacun (3 Adet)', 'Lahmacun', 200::numeric, NULL::integer, 'Antep Usulü Lahmacun 3 adet'),
        (4, 'Kaşarlı Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (5, 'Kıymalı Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (6, 'Kıymalı Kaşarlı Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (7, 'Kaşarlı Sucuklu Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (8, 'Kıymalı Yumurtalı Pide', 'Pide', 230::numeric, NULL::integer, ''),
        (9, 'Sucuklu Yumurtalı Pide', 'Pide', 200::numeric, NULL::integer, 'Sucuklu Yumurta'),
        (10, 'Sade Sucuklu Pide', 'Pide', 200::numeric, NULL::integer, ''),
        (11, 'Karışık Pide', 'Pide', 250::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 28;
    IF n <> 11 THEN
        RAISE EXCEPTION 'Beklenen 11 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Umut Lahmacun Fırını: 11 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 28
ORDER BY m.id;
