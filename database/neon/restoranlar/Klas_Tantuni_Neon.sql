-- =====================================================================
-- OBUMU - Klas Tantuni menüsü (restaurant_id = 19) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 10 kalem. Kaynak: menü fotoğrafı; Et Tantuni 280 (Açelya), elle yazılmış satır Yoğurtlu Et Tantuni 400 (13.12.2026). Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 19 AND name = 'Klas Tantuni') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 19 Klas Tantuni değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 19) THEN
        RAISE EXCEPTION 'Klas Tantuni için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Yoğurtlu Et Tantuni', 'Tantuni', 400::numeric, NULL::integer, ''),
        (2, 'Et Tantuni', 'Tantuni', 280::numeric, NULL::integer, ''),
        (3, 'Tavuk Döner', 'Döner', 170::numeric, NULL::integer, 'Tavuk Döner Dürüm'),
        (4, 'Pilav Üstü Tavuk Döner', 'Döner', 300::numeric, NULL::integer, 'Tavuk Döner Pilav Üstü'),
        (5, 'Ayran', 'İçecek', 40::numeric, NULL::integer, ''),
        (6, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (7, 'Kola', 'İçecek', 60::numeric, NULL::integer, 'Şişe Kola'),
        (8, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (9, '1 L Kola', 'İçecek', 120::numeric, NULL::integer, '1 Litre Kola'),
        (10, 'Su', 'İçecek', 10::numeric, NULL::integer, '0.5 Su')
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
        (1, 'Yoğurtlu Et Tantuni', 'Tantuni', 400::numeric, NULL::integer, ''),
        (2, 'Et Tantuni', 'Tantuni', 280::numeric, NULL::integer, ''),
        (3, 'Tavuk Döner', 'Döner', 170::numeric, NULL::integer, 'Tavuk Döner Dürüm'),
        (4, 'Pilav Üstü Tavuk Döner', 'Döner', 300::numeric, NULL::integer, 'Tavuk Döner Pilav Üstü'),
        (5, 'Ayran', 'İçecek', 40::numeric, NULL::integer, ''),
        (6, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (7, 'Kola', 'İçecek', 60::numeric, NULL::integer, 'Şişe Kola'),
        (8, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (9, '1 L Kola', 'İçecek', 120::numeric, NULL::integer, '1 Litre Kola'),
        (10, 'Su', 'İçecek', 10::numeric, NULL::integer, '0.5 Su')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Yoğurtlu Et Tantuni', 'Tantuni', 400::numeric, NULL::integer, ''),
        (2, 'Et Tantuni', 'Tantuni', 280::numeric, NULL::integer, ''),
        (3, 'Tavuk Döner', 'Döner', 170::numeric, NULL::integer, 'Tavuk Döner Dürüm'),
        (4, 'Pilav Üstü Tavuk Döner', 'Döner', 300::numeric, NULL::integer, 'Tavuk Döner Pilav Üstü'),
        (5, 'Ayran', 'İçecek', 40::numeric, NULL::integer, ''),
        (6, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (7, 'Kola', 'İçecek', 60::numeric, NULL::integer, 'Şişe Kola'),
        (8, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (9, '1 L Kola', 'İçecek', 120::numeric, NULL::integer, '1 Litre Kola'),
        (10, 'Su', 'İçecek', 10::numeric, NULL::integer, '0.5 Su')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 19, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Yoğurtlu Et Tantuni', 'Tantuni', 400::numeric, NULL::integer, ''),
        (2, 'Et Tantuni', 'Tantuni', 280::numeric, NULL::integer, ''),
        (3, 'Tavuk Döner', 'Döner', 170::numeric, NULL::integer, 'Tavuk Döner Dürüm'),
        (4, 'Pilav Üstü Tavuk Döner', 'Döner', 300::numeric, NULL::integer, 'Tavuk Döner Pilav Üstü'),
        (5, 'Ayran', 'İçecek', 40::numeric, NULL::integer, ''),
        (6, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (7, 'Kola', 'İçecek', 60::numeric, NULL::integer, 'Şişe Kola'),
        (8, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (9, '1 L Kola', 'İçecek', 120::numeric, NULL::integer, '1 Litre Kola'),
        (10, 'Su', 'İçecek', 10::numeric, NULL::integer, '0.5 Su')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 19;
    IF n <> 10 THEN
        RAISE EXCEPTION 'Beklenen 10 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Klas Tantuni: 10 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 19
ORDER BY m.id;
