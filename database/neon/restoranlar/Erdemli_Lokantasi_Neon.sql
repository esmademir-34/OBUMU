-- =====================================================================
-- OBUMU - Erdemli Lokantası menüsü (restaurant_id = 34) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 34 kalem. Kaynak: menü fotoğrafı + Açelya'nın düzeltmeleri (Nohut 230, Çoban Kavurma 200, Sade Yemek 200, Lahmacun 250) (13.12.2026). Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 34 AND name = 'Erdemli Lokantası') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 34 Erdemli Lokantası değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 34) THEN
        RAISE EXCEPTION 'Erdemli Lokantası için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Kuru Fasulye', 'Yemek', 220::numeric, NULL::integer, ''),
        (2, 'Nohut', 'Yemek', 230::numeric, NULL::integer, ''),
        (3, 'Musakka', 'Yemek', 220::numeric, NULL::integer, ''),
        (4, 'Bezelye', 'Yemek', 220::numeric, NULL::integer, ''),
        (5, 'Tavuk Sote', 'Yemek', 220::numeric, NULL::integer, ''),
        (6, 'Kiremit Tava', 'Yemek', 220::numeric, NULL::integer, ''),
        (7, 'Tavuk Kızartma', 'Yemek', 220::numeric, NULL::integer, ''),
        (8, 'Mantı', 'Yemek', 220::numeric, NULL::integer, ''),
        (9, 'Güveç', 'Yemek', 220::numeric, NULL::integer, ''),
        (10, 'Karnıyarık', 'Yemek', 220::numeric, NULL::integer, ''),
        (11, 'İzmir Köfte', 'Yemek', 220::numeric, NULL::integer, ''),
        (12, 'Sebzeli Köfte', 'Yemek', 220::numeric, NULL::integer, ''),
        (13, 'Çoban Kavurma', 'Yemek', 200::numeric, NULL::integer, ''),
        (14, 'Sade Sulu Yemek', 'Yemek', 200::numeric, NULL::integer, 'Sade Yemek'),
        (15, 'Paça Çorbası', 'Çorba', 280::numeric, NULL::integer, 'Paça'),
        (16, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, 'Mercimek'),
        (17, 'Tavuk Çorbası', 'Çorba', 170::numeric, NULL::integer, 'Tavuk Çorbası'),
        (18, 'Sütlaç', 'Tatlı', 100::numeric, NULL::integer, ''),
        (19, 'Adana Kebap Servis', 'Izgara', 550::numeric, NULL::integer, 'Adana Kebap'),
        (20, 'Tavuk Şiş Servis', 'Izgara', 500::numeric, NULL::integer, 'Tavuk Şiş'),
        (21, 'Kanat Servis', 'Izgara', 550::numeric, NULL::integer, 'Kanat'),
        (22, 'Tavuk Dürüm', 'Izgara', 200::numeric, NULL::integer, ''),
        (23, 'Kebap Dürüm', 'Izgara', 250::numeric, NULL::integer, ''),
        (24, 'Sade Pilav', 'Yemek', 130::numeric, NULL::integer, ''),
        (25, 'Kuşbaşılı Pide', 'Pide', 550::numeric, NULL::integer, ''),
        (26, 'Peynirli Pide', 'Pide', 250::numeric, NULL::integer, ''),
        (27, 'Kıymalı Pide', 'Pide', 550::numeric, NULL::integer, ''),
        (28, 'Lahmacun Porsiyon', 'Lahmacun', 250::numeric, NULL::integer, 'Lahmacun'),
        (29, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (30, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (31, 'Şalgam', 'İçecek', 70::numeric, NULL::integer, ''),
        (32, 'Ayran', 'İçecek', 40::numeric, NULL::integer, ''),
        (33, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (34, 'Soda', 'İçecek', 40::numeric, NULL::integer, '')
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
        (1, 'Kuru Fasulye', 'Yemek', 220::numeric, NULL::integer, ''),
        (2, 'Nohut', 'Yemek', 230::numeric, NULL::integer, ''),
        (3, 'Musakka', 'Yemek', 220::numeric, NULL::integer, ''),
        (4, 'Bezelye', 'Yemek', 220::numeric, NULL::integer, ''),
        (5, 'Tavuk Sote', 'Yemek', 220::numeric, NULL::integer, ''),
        (6, 'Kiremit Tava', 'Yemek', 220::numeric, NULL::integer, ''),
        (7, 'Tavuk Kızartma', 'Yemek', 220::numeric, NULL::integer, ''),
        (8, 'Mantı', 'Yemek', 220::numeric, NULL::integer, ''),
        (9, 'Güveç', 'Yemek', 220::numeric, NULL::integer, ''),
        (10, 'Karnıyarık', 'Yemek', 220::numeric, NULL::integer, ''),
        (11, 'İzmir Köfte', 'Yemek', 220::numeric, NULL::integer, ''),
        (12, 'Sebzeli Köfte', 'Yemek', 220::numeric, NULL::integer, ''),
        (13, 'Çoban Kavurma', 'Yemek', 200::numeric, NULL::integer, ''),
        (14, 'Sade Sulu Yemek', 'Yemek', 200::numeric, NULL::integer, 'Sade Yemek'),
        (15, 'Paça Çorbası', 'Çorba', 280::numeric, NULL::integer, 'Paça'),
        (16, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, 'Mercimek'),
        (17, 'Tavuk Çorbası', 'Çorba', 170::numeric, NULL::integer, 'Tavuk Çorbası'),
        (18, 'Sütlaç', 'Tatlı', 100::numeric, NULL::integer, ''),
        (19, 'Adana Kebap Servis', 'Izgara', 550::numeric, NULL::integer, 'Adana Kebap'),
        (20, 'Tavuk Şiş Servis', 'Izgara', 500::numeric, NULL::integer, 'Tavuk Şiş'),
        (21, 'Kanat Servis', 'Izgara', 550::numeric, NULL::integer, 'Kanat'),
        (22, 'Tavuk Dürüm', 'Izgara', 200::numeric, NULL::integer, ''),
        (23, 'Kebap Dürüm', 'Izgara', 250::numeric, NULL::integer, ''),
        (24, 'Sade Pilav', 'Yemek', 130::numeric, NULL::integer, ''),
        (25, 'Kuşbaşılı Pide', 'Pide', 550::numeric, NULL::integer, ''),
        (26, 'Peynirli Pide', 'Pide', 250::numeric, NULL::integer, ''),
        (27, 'Kıymalı Pide', 'Pide', 550::numeric, NULL::integer, ''),
        (28, 'Lahmacun Porsiyon', 'Lahmacun', 250::numeric, NULL::integer, 'Lahmacun'),
        (29, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (30, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (31, 'Şalgam', 'İçecek', 70::numeric, NULL::integer, ''),
        (32, 'Ayran', 'İçecek', 40::numeric, NULL::integer, ''),
        (33, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (34, 'Soda', 'İçecek', 40::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Kuru Fasulye', 'Yemek', 220::numeric, NULL::integer, ''),
        (2, 'Nohut', 'Yemek', 230::numeric, NULL::integer, ''),
        (3, 'Musakka', 'Yemek', 220::numeric, NULL::integer, ''),
        (4, 'Bezelye', 'Yemek', 220::numeric, NULL::integer, ''),
        (5, 'Tavuk Sote', 'Yemek', 220::numeric, NULL::integer, ''),
        (6, 'Kiremit Tava', 'Yemek', 220::numeric, NULL::integer, ''),
        (7, 'Tavuk Kızartma', 'Yemek', 220::numeric, NULL::integer, ''),
        (8, 'Mantı', 'Yemek', 220::numeric, NULL::integer, ''),
        (9, 'Güveç', 'Yemek', 220::numeric, NULL::integer, ''),
        (10, 'Karnıyarık', 'Yemek', 220::numeric, NULL::integer, ''),
        (11, 'İzmir Köfte', 'Yemek', 220::numeric, NULL::integer, ''),
        (12, 'Sebzeli Köfte', 'Yemek', 220::numeric, NULL::integer, ''),
        (13, 'Çoban Kavurma', 'Yemek', 200::numeric, NULL::integer, ''),
        (14, 'Sade Sulu Yemek', 'Yemek', 200::numeric, NULL::integer, 'Sade Yemek'),
        (15, 'Paça Çorbası', 'Çorba', 280::numeric, NULL::integer, 'Paça'),
        (16, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, 'Mercimek'),
        (17, 'Tavuk Çorbası', 'Çorba', 170::numeric, NULL::integer, 'Tavuk Çorbası'),
        (18, 'Sütlaç', 'Tatlı', 100::numeric, NULL::integer, ''),
        (19, 'Adana Kebap Servis', 'Izgara', 550::numeric, NULL::integer, 'Adana Kebap'),
        (20, 'Tavuk Şiş Servis', 'Izgara', 500::numeric, NULL::integer, 'Tavuk Şiş'),
        (21, 'Kanat Servis', 'Izgara', 550::numeric, NULL::integer, 'Kanat'),
        (22, 'Tavuk Dürüm', 'Izgara', 200::numeric, NULL::integer, ''),
        (23, 'Kebap Dürüm', 'Izgara', 250::numeric, NULL::integer, ''),
        (24, 'Sade Pilav', 'Yemek', 130::numeric, NULL::integer, ''),
        (25, 'Kuşbaşılı Pide', 'Pide', 550::numeric, NULL::integer, ''),
        (26, 'Peynirli Pide', 'Pide', 250::numeric, NULL::integer, ''),
        (27, 'Kıymalı Pide', 'Pide', 550::numeric, NULL::integer, ''),
        (28, 'Lahmacun Porsiyon', 'Lahmacun', 250::numeric, NULL::integer, 'Lahmacun'),
        (29, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (30, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (31, 'Şalgam', 'İçecek', 70::numeric, NULL::integer, ''),
        (32, 'Ayran', 'İçecek', 40::numeric, NULL::integer, ''),
        (33, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (34, 'Soda', 'İçecek', 40::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 34, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Kuru Fasulye', 'Yemek', 220::numeric, NULL::integer, ''),
        (2, 'Nohut', 'Yemek', 230::numeric, NULL::integer, ''),
        (3, 'Musakka', 'Yemek', 220::numeric, NULL::integer, ''),
        (4, 'Bezelye', 'Yemek', 220::numeric, NULL::integer, ''),
        (5, 'Tavuk Sote', 'Yemek', 220::numeric, NULL::integer, ''),
        (6, 'Kiremit Tava', 'Yemek', 220::numeric, NULL::integer, ''),
        (7, 'Tavuk Kızartma', 'Yemek', 220::numeric, NULL::integer, ''),
        (8, 'Mantı', 'Yemek', 220::numeric, NULL::integer, ''),
        (9, 'Güveç', 'Yemek', 220::numeric, NULL::integer, ''),
        (10, 'Karnıyarık', 'Yemek', 220::numeric, NULL::integer, ''),
        (11, 'İzmir Köfte', 'Yemek', 220::numeric, NULL::integer, ''),
        (12, 'Sebzeli Köfte', 'Yemek', 220::numeric, NULL::integer, ''),
        (13, 'Çoban Kavurma', 'Yemek', 200::numeric, NULL::integer, ''),
        (14, 'Sade Sulu Yemek', 'Yemek', 200::numeric, NULL::integer, 'Sade Yemek'),
        (15, 'Paça Çorbası', 'Çorba', 280::numeric, NULL::integer, 'Paça'),
        (16, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, 'Mercimek'),
        (17, 'Tavuk Çorbası', 'Çorba', 170::numeric, NULL::integer, 'Tavuk Çorbası'),
        (18, 'Sütlaç', 'Tatlı', 100::numeric, NULL::integer, ''),
        (19, 'Adana Kebap Servis', 'Izgara', 550::numeric, NULL::integer, 'Adana Kebap'),
        (20, 'Tavuk Şiş Servis', 'Izgara', 500::numeric, NULL::integer, 'Tavuk Şiş'),
        (21, 'Kanat Servis', 'Izgara', 550::numeric, NULL::integer, 'Kanat'),
        (22, 'Tavuk Dürüm', 'Izgara', 200::numeric, NULL::integer, ''),
        (23, 'Kebap Dürüm', 'Izgara', 250::numeric, NULL::integer, ''),
        (24, 'Sade Pilav', 'Yemek', 130::numeric, NULL::integer, ''),
        (25, 'Kuşbaşılı Pide', 'Pide', 550::numeric, NULL::integer, ''),
        (26, 'Peynirli Pide', 'Pide', 250::numeric, NULL::integer, ''),
        (27, 'Kıymalı Pide', 'Pide', 550::numeric, NULL::integer, ''),
        (28, 'Lahmacun Porsiyon', 'Lahmacun', 250::numeric, NULL::integer, 'Lahmacun'),
        (29, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (30, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (31, 'Şalgam', 'İçecek', 70::numeric, NULL::integer, ''),
        (32, 'Ayran', 'İçecek', 40::numeric, NULL::integer, ''),
        (33, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (34, 'Soda', 'İçecek', 40::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 34;
    IF n <> 34 THEN
        RAISE EXCEPTION 'Beklenen 34 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Erdemli Lokantası: 34 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 34
ORDER BY m.id;
