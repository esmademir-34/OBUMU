-- =====================================================================
-- OBUMU - Poyraz Lokantası menüsü (restaurant_id = 33) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 11 kalem. Kaynak: fiyat listesi fotoğrafı (14.12.2026). Izgaraların porsiyon/dürüm olduğu belirtilmediği için menüdeki adlarıyla ayrı ürün. Gramaj yalnızca 1 kg tavukta.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 33 AND name = 'Poyraz Lokantası') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 33 Poyraz Lokantası değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 33) THEN
        RAISE EXCEPTION 'Poyraz Lokantası için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Sulu Yemek', 'Yemek', 190::numeric, NULL::integer, ''),
        (2, 'Kebap', 'Izgara', 200::numeric, NULL::integer, ''),
        (3, 'Ciğer Şiş', 'Izgara', 200::numeric, NULL::integer, ''),
        (4, 'Kuşbaşı', 'Izgara', 200::numeric, NULL::integer, ''),
        (5, 'Tavuk Şiş', 'Izgara', 150::numeric, NULL::integer, ''),
        (6, 'Nohut Dürüm', 'Yemek', 140::numeric, NULL::integer, ''),
        (7, 'Ciğer Kavurma', 'Yemek', 140::numeric, NULL::integer, ''),
        (8, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, ''),
        (9, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (10, 'Tavuk Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (11, 'Kilo Tavuk', 'Tavuk', 550::numeric, 1000::integer, '1 Kg Tavuk')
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
        (1, 'Sulu Yemek', 'Yemek', 190::numeric, NULL::integer, ''),
        (2, 'Kebap', 'Izgara', 200::numeric, NULL::integer, ''),
        (3, 'Ciğer Şiş', 'Izgara', 200::numeric, NULL::integer, ''),
        (4, 'Kuşbaşı', 'Izgara', 200::numeric, NULL::integer, ''),
        (5, 'Tavuk Şiş', 'Izgara', 150::numeric, NULL::integer, ''),
        (6, 'Nohut Dürüm', 'Yemek', 140::numeric, NULL::integer, ''),
        (7, 'Ciğer Kavurma', 'Yemek', 140::numeric, NULL::integer, ''),
        (8, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, ''),
        (9, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (10, 'Tavuk Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (11, 'Kilo Tavuk', 'Tavuk', 550::numeric, 1000::integer, '1 Kg Tavuk')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Sulu Yemek', 'Yemek', 190::numeric, NULL::integer, ''),
        (2, 'Kebap', 'Izgara', 200::numeric, NULL::integer, ''),
        (3, 'Ciğer Şiş', 'Izgara', 200::numeric, NULL::integer, ''),
        (4, 'Kuşbaşı', 'Izgara', 200::numeric, NULL::integer, ''),
        (5, 'Tavuk Şiş', 'Izgara', 150::numeric, NULL::integer, ''),
        (6, 'Nohut Dürüm', 'Yemek', 140::numeric, NULL::integer, ''),
        (7, 'Ciğer Kavurma', 'Yemek', 140::numeric, NULL::integer, ''),
        (8, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, ''),
        (9, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (10, 'Tavuk Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (11, 'Kilo Tavuk', 'Tavuk', 550::numeric, 1000::integer, '1 Kg Tavuk')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 33, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Sulu Yemek', 'Yemek', 190::numeric, NULL::integer, ''),
        (2, 'Kebap', 'Izgara', 200::numeric, NULL::integer, ''),
        (3, 'Ciğer Şiş', 'Izgara', 200::numeric, NULL::integer, ''),
        (4, 'Kuşbaşı', 'Izgara', 200::numeric, NULL::integer, ''),
        (5, 'Tavuk Şiş', 'Izgara', 150::numeric, NULL::integer, ''),
        (6, 'Nohut Dürüm', 'Yemek', 140::numeric, NULL::integer, ''),
        (7, 'Ciğer Kavurma', 'Yemek', 140::numeric, NULL::integer, ''),
        (8, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, ''),
        (9, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (10, 'Tavuk Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (11, 'Kilo Tavuk', 'Tavuk', 550::numeric, 1000::integer, '1 Kg Tavuk')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 33;
    IF n <> 11 THEN
        RAISE EXCEPTION 'Beklenen 11 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Poyraz Lokantası: 11 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 33
ORDER BY m.id;
