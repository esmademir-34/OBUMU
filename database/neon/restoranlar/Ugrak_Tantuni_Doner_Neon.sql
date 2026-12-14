-- =====================================================================
-- OBUMU - Uğrak Tantuni & Döner menüsü (restaurant_id = 24) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 18 kalem. Kaynak: menü fotoğrafı (13.12.2026). Pilav üstüler döner (Açelya). 1 Litre Kola fiyatsız olduğu için eklenmedi. Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 24 AND name = 'Uğrak Tantuni & Döner') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 24 Uğrak Tantuni & Döner değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 24) THEN
        RAISE EXCEPTION 'Uğrak Tantuni & Döner için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Et Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (2, 'Tavuk Tantuni', 'Tantuni', 150::numeric, NULL::integer, ''),
        (3, 'Tavuk Döner', 'Döner', 150::numeric, NULL::integer, ''),
        (4, 'Pilav Üstü Tavuk Döner', 'Döner', 280::numeric, NULL::integer, 'Pilav Üstü Tavuk'),
        (5, 'Pilav Üstü Et Döner', 'Döner', 400::numeric, NULL::integer, 'Pilav Üstü Et'),
        (6, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (7, 'Yoğurtlu Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (8, 'Tavuk Çorbası', 'Çorba', 180::numeric, NULL::integer, ''),
        (9, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (10, 'Paça Çorbası', 'Çorba', 280::numeric, NULL::integer, ''),
        (11, 'Kuru Fasulye Pilav', 'Yemek', 280::numeric, NULL::integer, ''),
        (12, 'Ayran', 'İçecek', 30::numeric, NULL::integer, 'Kapalı Ayran'),
        (13, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (14, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (15, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (16, 'Kola', 'İçecek', 60::numeric, NULL::integer, 'Şişe Kola'),
        (17, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (18, 'Çay', 'İçecek', 20::numeric, NULL::integer, '')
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
        (1, 'Et Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (2, 'Tavuk Tantuni', 'Tantuni', 150::numeric, NULL::integer, ''),
        (3, 'Tavuk Döner', 'Döner', 150::numeric, NULL::integer, ''),
        (4, 'Pilav Üstü Tavuk Döner', 'Döner', 280::numeric, NULL::integer, 'Pilav Üstü Tavuk'),
        (5, 'Pilav Üstü Et Döner', 'Döner', 400::numeric, NULL::integer, 'Pilav Üstü Et'),
        (6, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (7, 'Yoğurtlu Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (8, 'Tavuk Çorbası', 'Çorba', 180::numeric, NULL::integer, ''),
        (9, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (10, 'Paça Çorbası', 'Çorba', 280::numeric, NULL::integer, ''),
        (11, 'Kuru Fasulye Pilav', 'Yemek', 280::numeric, NULL::integer, ''),
        (12, 'Ayran', 'İçecek', 30::numeric, NULL::integer, 'Kapalı Ayran'),
        (13, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (14, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (15, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (16, 'Kola', 'İçecek', 60::numeric, NULL::integer, 'Şişe Kola'),
        (17, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (18, 'Çay', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Et Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (2, 'Tavuk Tantuni', 'Tantuni', 150::numeric, NULL::integer, ''),
        (3, 'Tavuk Döner', 'Döner', 150::numeric, NULL::integer, ''),
        (4, 'Pilav Üstü Tavuk Döner', 'Döner', 280::numeric, NULL::integer, 'Pilav Üstü Tavuk'),
        (5, 'Pilav Üstü Et Döner', 'Döner', 400::numeric, NULL::integer, 'Pilav Üstü Et'),
        (6, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (7, 'Yoğurtlu Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (8, 'Tavuk Çorbası', 'Çorba', 180::numeric, NULL::integer, ''),
        (9, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (10, 'Paça Çorbası', 'Çorba', 280::numeric, NULL::integer, ''),
        (11, 'Kuru Fasulye Pilav', 'Yemek', 280::numeric, NULL::integer, ''),
        (12, 'Ayran', 'İçecek', 30::numeric, NULL::integer, 'Kapalı Ayran'),
        (13, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (14, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (15, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (16, 'Kola', 'İçecek', 60::numeric, NULL::integer, 'Şişe Kola'),
        (17, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (18, 'Çay', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 24, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Et Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (2, 'Tavuk Tantuni', 'Tantuni', 150::numeric, NULL::integer, ''),
        (3, 'Tavuk Döner', 'Döner', 150::numeric, NULL::integer, ''),
        (4, 'Pilav Üstü Tavuk Döner', 'Döner', 280::numeric, NULL::integer, 'Pilav Üstü Tavuk'),
        (5, 'Pilav Üstü Et Döner', 'Döner', 400::numeric, NULL::integer, 'Pilav Üstü Et'),
        (6, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (7, 'Yoğurtlu Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (8, 'Tavuk Çorbası', 'Çorba', 180::numeric, NULL::integer, ''),
        (9, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (10, 'Paça Çorbası', 'Çorba', 280::numeric, NULL::integer, ''),
        (11, 'Kuru Fasulye Pilav', 'Yemek', 280::numeric, NULL::integer, ''),
        (12, 'Ayran', 'İçecek', 30::numeric, NULL::integer, 'Kapalı Ayran'),
        (13, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (14, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (15, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (16, 'Kola', 'İçecek', 60::numeric, NULL::integer, 'Şişe Kola'),
        (17, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (18, 'Çay', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 24;
    IF n <> 18 THEN
        RAISE EXCEPTION 'Beklenen 18 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Uğrak Tantuni & Döner: 18 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 24
ORDER BY m.id;
