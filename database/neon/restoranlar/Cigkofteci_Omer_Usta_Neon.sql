-- =====================================================================
-- OBUMU - Çiğköfteci Ömer Usta menüsü (restaurant_id = 32) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 19 kalem. Kaynak: fiyat panosu + Açelya'nın ilettiği fiyatlar (14.12.2026). Çiğ köfte, dürüm, içecekler ve ayran/şalgam boyları dahil TEK dosya.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 32 AND name = 'Çiğköfteci Ömer Usta') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 32 Çiğköfteci Ömer Usta değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 32) THEN
        RAISE EXCEPTION 'Çiğköfteci Ömer Usta için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Çiğ Köfte', 'Çiğ Köfte', 530::numeric, 1000::integer, 'Kg (4 kişilik)'),
        (2, 'Çiğ Köfte', 'Çiğ Köfte', 430::numeric, NULL::integer, 'Aile Boyu (3 kişilik)'),
        (3, 'Çiğ Köfte', 'Çiğ Köfte', 265::numeric, NULL::integer, 'Porsiyon (2 kişilik)'),
        (4, 'Çiğ Köfte', 'Çiğ Köfte', 150::numeric, NULL::integer, 'Yarım Porsiyon (1 kişilik)'),
        (5, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 80::numeric, 100::integer, 'Dürüm'),
        (6, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 90::numeric, 130::integer, 'Mega Dürüm'),
        (7, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 100::numeric, 170::integer, 'Jumbo Dürüm'),
        (8, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (9, '1 L Kola', 'İçecek', 100::numeric, NULL::integer, '1 Litre Kola'),
        (10, '2,5 L Kola', 'İçecek', 120::numeric, NULL::integer, '2,5 Litre Kola'),
        (11, 'Su', 'İçecek', 15::numeric, NULL::integer, ''),
        (12, 'Soda', 'İçecek', 20::numeric, NULL::integer, 'Sade Soda'),
        (13, 'Meyveli Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (14, 'Ayran Küçük', 'İçecek', 25::numeric, NULL::integer, 'Küçük Boy Ayran'),
        (15, 'Ayran Büyük', 'İçecek', 35::numeric, NULL::integer, 'Büyük Boy Ayran'),
        (16, '1 L Ayran', 'İçecek', 80::numeric, NULL::integer, '1 Litre Ayran'),
        (17, 'Şalgam', 'İçecek', 30::numeric, NULL::integer, 'Küçük Şalgam'),
        (18, 'Şalgam', 'İçecek', 35::numeric, NULL::integer, 'Büyük Şalgam'),
        (19, '1 L Şalgam', 'İçecek', 80::numeric, NULL::integer, '1 Litre Şalgam')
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
        (1, 'Çiğ Köfte', 'Çiğ Köfte', 530::numeric, 1000::integer, 'Kg (4 kişilik)'),
        (2, 'Çiğ Köfte', 'Çiğ Köfte', 430::numeric, NULL::integer, 'Aile Boyu (3 kişilik)'),
        (3, 'Çiğ Köfte', 'Çiğ Köfte', 265::numeric, NULL::integer, 'Porsiyon (2 kişilik)'),
        (4, 'Çiğ Köfte', 'Çiğ Köfte', 150::numeric, NULL::integer, 'Yarım Porsiyon (1 kişilik)'),
        (5, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 80::numeric, 100::integer, 'Dürüm'),
        (6, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 90::numeric, 130::integer, 'Mega Dürüm'),
        (7, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 100::numeric, 170::integer, 'Jumbo Dürüm'),
        (8, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (9, '1 L Kola', 'İçecek', 100::numeric, NULL::integer, '1 Litre Kola'),
        (10, '2,5 L Kola', 'İçecek', 120::numeric, NULL::integer, '2,5 Litre Kola'),
        (11, 'Su', 'İçecek', 15::numeric, NULL::integer, ''),
        (12, 'Soda', 'İçecek', 20::numeric, NULL::integer, 'Sade Soda'),
        (13, 'Meyveli Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (14, 'Ayran Küçük', 'İçecek', 25::numeric, NULL::integer, 'Küçük Boy Ayran'),
        (15, 'Ayran Büyük', 'İçecek', 35::numeric, NULL::integer, 'Büyük Boy Ayran'),
        (16, '1 L Ayran', 'İçecek', 80::numeric, NULL::integer, '1 Litre Ayran'),
        (17, 'Şalgam', 'İçecek', 30::numeric, NULL::integer, 'Küçük Şalgam'),
        (18, 'Şalgam', 'İçecek', 35::numeric, NULL::integer, 'Büyük Şalgam'),
        (19, '1 L Şalgam', 'İçecek', 80::numeric, NULL::integer, '1 Litre Şalgam')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Çiğ Köfte', 'Çiğ Köfte', 530::numeric, 1000::integer, 'Kg (4 kişilik)'),
        (2, 'Çiğ Köfte', 'Çiğ Köfte', 430::numeric, NULL::integer, 'Aile Boyu (3 kişilik)'),
        (3, 'Çiğ Köfte', 'Çiğ Köfte', 265::numeric, NULL::integer, 'Porsiyon (2 kişilik)'),
        (4, 'Çiğ Köfte', 'Çiğ Köfte', 150::numeric, NULL::integer, 'Yarım Porsiyon (1 kişilik)'),
        (5, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 80::numeric, 100::integer, 'Dürüm'),
        (6, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 90::numeric, 130::integer, 'Mega Dürüm'),
        (7, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 100::numeric, 170::integer, 'Jumbo Dürüm'),
        (8, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (9, '1 L Kola', 'İçecek', 100::numeric, NULL::integer, '1 Litre Kola'),
        (10, '2,5 L Kola', 'İçecek', 120::numeric, NULL::integer, '2,5 Litre Kola'),
        (11, 'Su', 'İçecek', 15::numeric, NULL::integer, ''),
        (12, 'Soda', 'İçecek', 20::numeric, NULL::integer, 'Sade Soda'),
        (13, 'Meyveli Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (14, 'Ayran Küçük', 'İçecek', 25::numeric, NULL::integer, 'Küçük Boy Ayran'),
        (15, 'Ayran Büyük', 'İçecek', 35::numeric, NULL::integer, 'Büyük Boy Ayran'),
        (16, '1 L Ayran', 'İçecek', 80::numeric, NULL::integer, '1 Litre Ayran'),
        (17, 'Şalgam', 'İçecek', 30::numeric, NULL::integer, 'Küçük Şalgam'),
        (18, 'Şalgam', 'İçecek', 35::numeric, NULL::integer, 'Büyük Şalgam'),
        (19, '1 L Şalgam', 'İçecek', 80::numeric, NULL::integer, '1 Litre Şalgam')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 32, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Çiğ Köfte', 'Çiğ Köfte', 530::numeric, 1000::integer, 'Kg (4 kişilik)'),
        (2, 'Çiğ Köfte', 'Çiğ Köfte', 430::numeric, NULL::integer, 'Aile Boyu (3 kişilik)'),
        (3, 'Çiğ Köfte', 'Çiğ Köfte', 265::numeric, NULL::integer, 'Porsiyon (2 kişilik)'),
        (4, 'Çiğ Köfte', 'Çiğ Köfte', 150::numeric, NULL::integer, 'Yarım Porsiyon (1 kişilik)'),
        (5, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 80::numeric, 100::integer, 'Dürüm'),
        (6, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 90::numeric, 130::integer, 'Mega Dürüm'),
        (7, 'Çiğ Köfte Dürüm', 'Çiğ Köfte', 100::numeric, 170::integer, 'Jumbo Dürüm'),
        (8, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (9, '1 L Kola', 'İçecek', 100::numeric, NULL::integer, '1 Litre Kola'),
        (10, '2,5 L Kola', 'İçecek', 120::numeric, NULL::integer, '2,5 Litre Kola'),
        (11, 'Su', 'İçecek', 15::numeric, NULL::integer, ''),
        (12, 'Soda', 'İçecek', 20::numeric, NULL::integer, 'Sade Soda'),
        (13, 'Meyveli Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (14, 'Ayran Küçük', 'İçecek', 25::numeric, NULL::integer, 'Küçük Boy Ayran'),
        (15, 'Ayran Büyük', 'İçecek', 35::numeric, NULL::integer, 'Büyük Boy Ayran'),
        (16, '1 L Ayran', 'İçecek', 80::numeric, NULL::integer, '1 Litre Ayran'),
        (17, 'Şalgam', 'İçecek', 30::numeric, NULL::integer, 'Küçük Şalgam'),
        (18, 'Şalgam', 'İçecek', 35::numeric, NULL::integer, 'Büyük Şalgam'),
        (19, '1 L Şalgam', 'İçecek', 80::numeric, NULL::integer, '1 Litre Şalgam')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 32;
    IF n <> 19 THEN
        RAISE EXCEPTION 'Beklenen 19 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Çiğköfteci Ömer Usta: 19 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 32
ORDER BY m.id;
