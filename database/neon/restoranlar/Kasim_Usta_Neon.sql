-- =====================================================================
-- OBUMU - Meşhur Tantunici Kasım Usta menüsü (restaurant_id = 5) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 15 kalem. Kaynak: esnafmenu.com QR menü ekran görüntüleri (13.12.2026). Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 5 AND name = 'Meşhur Tantunici Kasım Usta') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 5 Meşhur Tantunici Kasım Usta değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 5) THEN
        RAISE EXCEPTION 'Meşhur Tantunici Kasım Usta için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Tavuk Tantuni (Somun)', 'Tantuni', 170::numeric, NULL::integer, 'Tavuk Tantuni (Somun Ekmek)'),
        (2, 'Tavuk Tantuni (Lavaş)', 'Tantuni', 170::numeric, NULL::integer, ''),
        (3, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (4, 'Tavuk Tantuni (Açık)', 'Tantuni', 170::numeric, NULL::integer, 'Açık Ekmek Tavuk Tantuni'),
        (5, 'Et Tantuni (Somun)', 'Tantuni', 300::numeric, NULL::integer, 'Et Tantuni (Somun Ekmek)'),
        (6, 'Et Tantuni (Lavaş)', 'Tantuni', 300::numeric, NULL::integer, ''),
        (7, 'Yoğurtlu Et Tantuni', 'Tantuni', 320::numeric, NULL::integer, ''),
        (8, 'Et Tantuni (Açık)', 'Tantuni', 300::numeric, NULL::integer, 'Açık Ekmek Et Tantuni'),
        (9, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (10, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (11, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (12, 'Ayran', 'İçecek', 30::numeric, NULL::integer, 'Kapalı Ayran'),
        (13, 'Kola', 'İçecek', 50::numeric, NULL::integer, 'Şişe Kola'),
        (14, 'Şalgam', 'İçecek', 40::numeric, NULL::integer, 'Şişe Şalgam'),
        (15, 'Şalgam', 'İçecek', 40::numeric, NULL::integer, 'Bardak Şalgam')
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
        (1, 'Tavuk Tantuni (Somun)', 'Tantuni', 170::numeric, NULL::integer, 'Tavuk Tantuni (Somun Ekmek)'),
        (2, 'Tavuk Tantuni (Lavaş)', 'Tantuni', 170::numeric, NULL::integer, ''),
        (3, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (4, 'Tavuk Tantuni (Açık)', 'Tantuni', 170::numeric, NULL::integer, 'Açık Ekmek Tavuk Tantuni'),
        (5, 'Et Tantuni (Somun)', 'Tantuni', 300::numeric, NULL::integer, 'Et Tantuni (Somun Ekmek)'),
        (6, 'Et Tantuni (Lavaş)', 'Tantuni', 300::numeric, NULL::integer, ''),
        (7, 'Yoğurtlu Et Tantuni', 'Tantuni', 320::numeric, NULL::integer, ''),
        (8, 'Et Tantuni (Açık)', 'Tantuni', 300::numeric, NULL::integer, 'Açık Ekmek Et Tantuni'),
        (9, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (10, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (11, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (12, 'Ayran', 'İçecek', 30::numeric, NULL::integer, 'Kapalı Ayran'),
        (13, 'Kola', 'İçecek', 50::numeric, NULL::integer, 'Şişe Kola'),
        (14, 'Şalgam', 'İçecek', 40::numeric, NULL::integer, 'Şişe Şalgam'),
        (15, 'Şalgam', 'İçecek', 40::numeric, NULL::integer, 'Bardak Şalgam')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Tavuk Tantuni (Somun)', 'Tantuni', 170::numeric, NULL::integer, 'Tavuk Tantuni (Somun Ekmek)'),
        (2, 'Tavuk Tantuni (Lavaş)', 'Tantuni', 170::numeric, NULL::integer, ''),
        (3, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (4, 'Tavuk Tantuni (Açık)', 'Tantuni', 170::numeric, NULL::integer, 'Açık Ekmek Tavuk Tantuni'),
        (5, 'Et Tantuni (Somun)', 'Tantuni', 300::numeric, NULL::integer, 'Et Tantuni (Somun Ekmek)'),
        (6, 'Et Tantuni (Lavaş)', 'Tantuni', 300::numeric, NULL::integer, ''),
        (7, 'Yoğurtlu Et Tantuni', 'Tantuni', 320::numeric, NULL::integer, ''),
        (8, 'Et Tantuni (Açık)', 'Tantuni', 300::numeric, NULL::integer, 'Açık Ekmek Et Tantuni'),
        (9, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (10, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (11, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (12, 'Ayran', 'İçecek', 30::numeric, NULL::integer, 'Kapalı Ayran'),
        (13, 'Kola', 'İçecek', 50::numeric, NULL::integer, 'Şişe Kola'),
        (14, 'Şalgam', 'İçecek', 40::numeric, NULL::integer, 'Şişe Şalgam'),
        (15, 'Şalgam', 'İçecek', 40::numeric, NULL::integer, 'Bardak Şalgam')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 5, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Tavuk Tantuni (Somun)', 'Tantuni', 170::numeric, NULL::integer, 'Tavuk Tantuni (Somun Ekmek)'),
        (2, 'Tavuk Tantuni (Lavaş)', 'Tantuni', 170::numeric, NULL::integer, ''),
        (3, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (4, 'Tavuk Tantuni (Açık)', 'Tantuni', 170::numeric, NULL::integer, 'Açık Ekmek Tavuk Tantuni'),
        (5, 'Et Tantuni (Somun)', 'Tantuni', 300::numeric, NULL::integer, 'Et Tantuni (Somun Ekmek)'),
        (6, 'Et Tantuni (Lavaş)', 'Tantuni', 300::numeric, NULL::integer, ''),
        (7, 'Yoğurtlu Et Tantuni', 'Tantuni', 320::numeric, NULL::integer, ''),
        (8, 'Et Tantuni (Açık)', 'Tantuni', 300::numeric, NULL::integer, 'Açık Ekmek Et Tantuni'),
        (9, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (10, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (11, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (12, 'Ayran', 'İçecek', 30::numeric, NULL::integer, 'Kapalı Ayran'),
        (13, 'Kola', 'İçecek', 50::numeric, NULL::integer, 'Şişe Kola'),
        (14, 'Şalgam', 'İçecek', 40::numeric, NULL::integer, 'Şişe Şalgam'),
        (15, 'Şalgam', 'İçecek', 40::numeric, NULL::integer, 'Bardak Şalgam')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 5;
    IF n <> 15 THEN
        RAISE EXCEPTION 'Beklenen 15 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Meşhur Tantunici Kasım Usta: 15 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 5
ORDER BY m.id;
