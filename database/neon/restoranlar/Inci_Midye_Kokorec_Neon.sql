-- =====================================================================
-- OBUMU - İnci Midye Kokoreç Erdemli menüsü (restaurant_id = 12) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 27 kalem. Kaynak: masa menüsü fotoğrafı (13.12.2026). Midye Kg -> grams 1000; diğerlerinde gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 12 AND name = 'İnci Midye Kokoreç Erdemli') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 12 İnci Midye Kokoreç Erdemli değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 12) THEN
        RAISE EXCEPTION 'İnci Midye Kokoreç Erdemli için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Kokoreç', 'Kokoreç', 320::numeric, NULL::integer, ''),
        (2, 'Atom Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (3, 'Halka Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (4, 'İnci Special Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, 'İnci Special'),
        (5, 'Güveç Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (6, 'Çeyrek Kokoreç', 'Kokoreç', 190::numeric, NULL::integer, ''),
        (7, 'Köfte', 'Köfte', 320::numeric, NULL::integer, ''),
        (8, 'Köfte Servis', 'Yemek', 430::numeric, NULL::integer, ''),
        (9, 'Sucuk', 'Izgara', 320::numeric, NULL::integer, ''),
        (10, 'Sucuk Servis', 'Izgara', 430::numeric, NULL::integer, ''),
        (11, 'Midye', 'Midye', 700::numeric, 1000::integer, 'Midye Kg'),
        (12, 'Midye', 'Midye', 12::numeric, NULL::integer, 'Midye Tane Küçük'),
        (13, 'Midye', 'Midye', 15::numeric, NULL::integer, 'Midye Tane Orta'),
        (14, 'Midye', 'Midye', 20::numeric, NULL::integer, 'Midye Tane Büyük'),
        (15, 'Kızarmış Mumbar', 'Kokoreç', 460::numeric, NULL::integer, ''),
        (16, 'Haşlanmış Mumbar', 'Kokoreç', 440::numeric, NULL::integer, ''),
        (17, 'Haşlanmış Mumbar', 'Kokoreç', 240::numeric, NULL::integer, 'Yarım Haşlanmış Mumbar'),
        (18, 'Kızarmış Mumbar', 'Kokoreç', 260::numeric, NULL::integer, 'Yarım Kızarmış Mumbar'),
        (19, 'Şırdan', 'Kokoreç', 260::numeric, NULL::integer, ''),
        (20, 'Kola', 'İçecek', 60::numeric, NULL::integer, ''),
        (21, 'Fanta', 'İçecek', 60::numeric, NULL::integer, ''),
        (22, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (23, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, ''),
        (24, 'Sprite', 'İçecek', 60::numeric, NULL::integer, ''),
        (25, 'Meyveli Soda', 'İçecek', 40::numeric, NULL::integer, ''),
        (26, 'Soda', 'İçecek', 30::numeric, NULL::integer, 'Sade Soda'),
        (27, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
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
        (1, 'Kokoreç', 'Kokoreç', 320::numeric, NULL::integer, ''),
        (2, 'Atom Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (3, 'Halka Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (4, 'İnci Special Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, 'İnci Special'),
        (5, 'Güveç Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (6, 'Çeyrek Kokoreç', 'Kokoreç', 190::numeric, NULL::integer, ''),
        (7, 'Köfte', 'Köfte', 320::numeric, NULL::integer, ''),
        (8, 'Köfte Servis', 'Yemek', 430::numeric, NULL::integer, ''),
        (9, 'Sucuk', 'Izgara', 320::numeric, NULL::integer, ''),
        (10, 'Sucuk Servis', 'Izgara', 430::numeric, NULL::integer, ''),
        (11, 'Midye', 'Midye', 700::numeric, 1000::integer, 'Midye Kg'),
        (12, 'Midye', 'Midye', 12::numeric, NULL::integer, 'Midye Tane Küçük'),
        (13, 'Midye', 'Midye', 15::numeric, NULL::integer, 'Midye Tane Orta'),
        (14, 'Midye', 'Midye', 20::numeric, NULL::integer, 'Midye Tane Büyük'),
        (15, 'Kızarmış Mumbar', 'Kokoreç', 460::numeric, NULL::integer, ''),
        (16, 'Haşlanmış Mumbar', 'Kokoreç', 440::numeric, NULL::integer, ''),
        (17, 'Haşlanmış Mumbar', 'Kokoreç', 240::numeric, NULL::integer, 'Yarım Haşlanmış Mumbar'),
        (18, 'Kızarmış Mumbar', 'Kokoreç', 260::numeric, NULL::integer, 'Yarım Kızarmış Mumbar'),
        (19, 'Şırdan', 'Kokoreç', 260::numeric, NULL::integer, ''),
        (20, 'Kola', 'İçecek', 60::numeric, NULL::integer, ''),
        (21, 'Fanta', 'İçecek', 60::numeric, NULL::integer, ''),
        (22, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (23, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, ''),
        (24, 'Sprite', 'İçecek', 60::numeric, NULL::integer, ''),
        (25, 'Meyveli Soda', 'İçecek', 40::numeric, NULL::integer, ''),
        (26, 'Soda', 'İçecek', 30::numeric, NULL::integer, 'Sade Soda'),
        (27, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Kokoreç', 'Kokoreç', 320::numeric, NULL::integer, ''),
        (2, 'Atom Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (3, 'Halka Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (4, 'İnci Special Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, 'İnci Special'),
        (5, 'Güveç Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (6, 'Çeyrek Kokoreç', 'Kokoreç', 190::numeric, NULL::integer, ''),
        (7, 'Köfte', 'Köfte', 320::numeric, NULL::integer, ''),
        (8, 'Köfte Servis', 'Yemek', 430::numeric, NULL::integer, ''),
        (9, 'Sucuk', 'Izgara', 320::numeric, NULL::integer, ''),
        (10, 'Sucuk Servis', 'Izgara', 430::numeric, NULL::integer, ''),
        (11, 'Midye', 'Midye', 700::numeric, 1000::integer, 'Midye Kg'),
        (12, 'Midye', 'Midye', 12::numeric, NULL::integer, 'Midye Tane Küçük'),
        (13, 'Midye', 'Midye', 15::numeric, NULL::integer, 'Midye Tane Orta'),
        (14, 'Midye', 'Midye', 20::numeric, NULL::integer, 'Midye Tane Büyük'),
        (15, 'Kızarmış Mumbar', 'Kokoreç', 460::numeric, NULL::integer, ''),
        (16, 'Haşlanmış Mumbar', 'Kokoreç', 440::numeric, NULL::integer, ''),
        (17, 'Haşlanmış Mumbar', 'Kokoreç', 240::numeric, NULL::integer, 'Yarım Haşlanmış Mumbar'),
        (18, 'Kızarmış Mumbar', 'Kokoreç', 260::numeric, NULL::integer, 'Yarım Kızarmış Mumbar'),
        (19, 'Şırdan', 'Kokoreç', 260::numeric, NULL::integer, ''),
        (20, 'Kola', 'İçecek', 60::numeric, NULL::integer, ''),
        (21, 'Fanta', 'İçecek', 60::numeric, NULL::integer, ''),
        (22, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (23, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, ''),
        (24, 'Sprite', 'İçecek', 60::numeric, NULL::integer, ''),
        (25, 'Meyveli Soda', 'İçecek', 40::numeric, NULL::integer, ''),
        (26, 'Soda', 'İçecek', 30::numeric, NULL::integer, 'Sade Soda'),
        (27, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 12, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Kokoreç', 'Kokoreç', 320::numeric, NULL::integer, ''),
        (2, 'Atom Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (3, 'Halka Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (4, 'İnci Special Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, 'İnci Special'),
        (5, 'Güveç Kokoreç', 'Kokoreç', 430::numeric, NULL::integer, ''),
        (6, 'Çeyrek Kokoreç', 'Kokoreç', 190::numeric, NULL::integer, ''),
        (7, 'Köfte', 'Köfte', 320::numeric, NULL::integer, ''),
        (8, 'Köfte Servis', 'Yemek', 430::numeric, NULL::integer, ''),
        (9, 'Sucuk', 'Izgara', 320::numeric, NULL::integer, ''),
        (10, 'Sucuk Servis', 'Izgara', 430::numeric, NULL::integer, ''),
        (11, 'Midye', 'Midye', 700::numeric, 1000::integer, 'Midye Kg'),
        (12, 'Midye', 'Midye', 12::numeric, NULL::integer, 'Midye Tane Küçük'),
        (13, 'Midye', 'Midye', 15::numeric, NULL::integer, 'Midye Tane Orta'),
        (14, 'Midye', 'Midye', 20::numeric, NULL::integer, 'Midye Tane Büyük'),
        (15, 'Kızarmış Mumbar', 'Kokoreç', 460::numeric, NULL::integer, ''),
        (16, 'Haşlanmış Mumbar', 'Kokoreç', 440::numeric, NULL::integer, ''),
        (17, 'Haşlanmış Mumbar', 'Kokoreç', 240::numeric, NULL::integer, 'Yarım Haşlanmış Mumbar'),
        (18, 'Kızarmış Mumbar', 'Kokoreç', 260::numeric, NULL::integer, 'Yarım Kızarmış Mumbar'),
        (19, 'Şırdan', 'Kokoreç', 260::numeric, NULL::integer, ''),
        (20, 'Kola', 'İçecek', 60::numeric, NULL::integer, ''),
        (21, 'Fanta', 'İçecek', 60::numeric, NULL::integer, ''),
        (22, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (23, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, ''),
        (24, 'Sprite', 'İçecek', 60::numeric, NULL::integer, ''),
        (25, 'Meyveli Soda', 'İçecek', 40::numeric, NULL::integer, ''),
        (26, 'Soda', 'İçecek', 30::numeric, NULL::integer, 'Sade Soda'),
        (27, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 12;
    IF n <> 27 THEN
        RAISE EXCEPTION 'Beklenen 27 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'İnci Midye Kokoreç Erdemli: 27 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 12
ORDER BY m.id;
