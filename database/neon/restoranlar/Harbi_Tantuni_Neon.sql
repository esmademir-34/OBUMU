-- =====================================================================
-- OBUMU - Harbi Tantuni Döner Çorba menüsü (restaurant_id = 31) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 13 kalem. Kaynak: Açelya'nın ilettiği mesajlar (13.12.2026). Döner dürüm/servisin tavuk mu et mi olduğu belirtilmedi. Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 31 AND name = 'Harbi Tantuni Döner Çorba') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 31 Harbi Tantuni Döner Çorba değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 31) THEN
        RAISE EXCEPTION 'Harbi Tantuni Döner Çorba için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Et Tantuni', 'Tantuni', 270::numeric, NULL::integer, ''),
        (2, 'Tavuk Tantuni', 'Tantuni', 150::numeric, NULL::integer, ''),
        (3, 'Döner Dürüm', 'Döner', 150::numeric, NULL::integer, ''),
        (4, 'Döner Servis', 'Döner', 270::numeric, NULL::integer, ''),
        (5, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, ''),
        (6, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, 'Kelle Paça Çorbası'),
        (7, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 180::numeric, NULL::integer, ''),
        (8, 'Yoğurtlu Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (9, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (10, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola (Pepsi 330 ml)'),
        (11, 'Şalgam', 'İçecek', 30::numeric, NULL::integer, 'Bardak Şalgam'),
        (12, 'Ayran Küçük', 'İçecek', 30::numeric, NULL::integer, 'Küçük Ayran'),
        (13, '1 L Kola', 'İçecek', 120::numeric, NULL::integer, '1 Litre Kola')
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
        (1, 'Et Tantuni', 'Tantuni', 270::numeric, NULL::integer, ''),
        (2, 'Tavuk Tantuni', 'Tantuni', 150::numeric, NULL::integer, ''),
        (3, 'Döner Dürüm', 'Döner', 150::numeric, NULL::integer, ''),
        (4, 'Döner Servis', 'Döner', 270::numeric, NULL::integer, ''),
        (5, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, ''),
        (6, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, 'Kelle Paça Çorbası'),
        (7, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 180::numeric, NULL::integer, ''),
        (8, 'Yoğurtlu Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (9, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (10, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola (Pepsi 330 ml)'),
        (11, 'Şalgam', 'İçecek', 30::numeric, NULL::integer, 'Bardak Şalgam'),
        (12, 'Ayran Küçük', 'İçecek', 30::numeric, NULL::integer, 'Küçük Ayran'),
        (13, '1 L Kola', 'İçecek', 120::numeric, NULL::integer, '1 Litre Kola')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Et Tantuni', 'Tantuni', 270::numeric, NULL::integer, ''),
        (2, 'Tavuk Tantuni', 'Tantuni', 150::numeric, NULL::integer, ''),
        (3, 'Döner Dürüm', 'Döner', 150::numeric, NULL::integer, ''),
        (4, 'Döner Servis', 'Döner', 270::numeric, NULL::integer, ''),
        (5, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, ''),
        (6, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, 'Kelle Paça Çorbası'),
        (7, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 180::numeric, NULL::integer, ''),
        (8, 'Yoğurtlu Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (9, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (10, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola (Pepsi 330 ml)'),
        (11, 'Şalgam', 'İçecek', 30::numeric, NULL::integer, 'Bardak Şalgam'),
        (12, 'Ayran Küçük', 'İçecek', 30::numeric, NULL::integer, 'Küçük Ayran'),
        (13, '1 L Kola', 'İçecek', 120::numeric, NULL::integer, '1 Litre Kola')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 31, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Et Tantuni', 'Tantuni', 270::numeric, NULL::integer, ''),
        (2, 'Tavuk Tantuni', 'Tantuni', 150::numeric, NULL::integer, ''),
        (3, 'Döner Dürüm', 'Döner', 150::numeric, NULL::integer, ''),
        (4, 'Döner Servis', 'Döner', 270::numeric, NULL::integer, ''),
        (5, 'Mercimek Çorbası', 'Çorba', 120::numeric, NULL::integer, ''),
        (6, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, 'Kelle Paça Çorbası'),
        (7, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 180::numeric, NULL::integer, ''),
        (8, 'Yoğurtlu Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (9, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (10, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola (Pepsi 330 ml)'),
        (11, 'Şalgam', 'İçecek', 30::numeric, NULL::integer, 'Bardak Şalgam'),
        (12, 'Ayran Küçük', 'İçecek', 30::numeric, NULL::integer, 'Küçük Ayran'),
        (13, '1 L Kola', 'İçecek', 120::numeric, NULL::integer, '1 Litre Kola')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 31;
    IF n <> 13 THEN
        RAISE EXCEPTION 'Beklenen 13 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Harbi Tantuni Döner Çorba: 13 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 31
ORDER BY m.id;
