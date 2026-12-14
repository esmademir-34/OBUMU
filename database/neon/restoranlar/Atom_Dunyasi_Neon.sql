-- =====================================================================
-- OBUMU - Atom Dünyası menüsü (restaurant_id = 27) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 21 kalem. Kaynak: menü fotoğrafı + Açelya'nın ilettiği fiyatlar (14.12.2026). Milkshake ve dondurma menüden çıkarılmış, girilmedi. Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 27 AND name = 'Atom Dünyası') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 27 Atom Dünyası değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 27) THEN
        RAISE EXCEPTION 'Atom Dünyası için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Atom (İçecek)', 'İçecek', 120::numeric, NULL::integer, 'Atom'),
        (2, 'Avokado', 'İçecek', 150::numeric, NULL::integer, ''),
        (3, 'Muzlu Süt', 'İçecek', 120::numeric, NULL::integer, ''),
        (4, 'Portakal Suyu', 'İçecek', 120::numeric, NULL::integer, ''),
        (5, 'Nar Suyu', 'İçecek', 120::numeric, NULL::integer, ''),
        (6, 'Havuç Suyu', 'İçecek', 100::numeric, NULL::integer, ''),
        (7, 'Elma Suyu', 'İçecek', 100::numeric, NULL::integer, ''),
        (8, 'Limonata', 'İçecek', 100::numeric, NULL::integer, ''),
        (9, 'Buzlaç', 'İçecek', 100::numeric, NULL::integer, ''),
        (10, 'Çay', 'İçecek', 25::numeric, NULL::integer, ''),
        (11, 'Türk Kahvesi', 'Kahve', 100::numeric, NULL::integer, ''),
        (12, 'Nescafe', 'İçecek', 80::numeric, NULL::integer, ''),
        (13, 'Sıkma', 'Yemek', 70::numeric, NULL::integer, ''),
        (14, 'Börek', 'Yemek', 100::numeric, NULL::integer, ''),
        (15, 'Patatesli Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (16, 'Ispanaklı Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (17, 'Kaşarlı Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (18, 'Sucuklu Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (19, 'Kaşarlı Sucuklu Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (20, 'Kaşarlı Tost', 'Yemek', 200::numeric, NULL::integer, ''),
        (21, 'Sucuklu Tost', 'Yemek', 200::numeric, NULL::integer, '')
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
        (1, 'Atom (İçecek)', 'İçecek', 120::numeric, NULL::integer, 'Atom'),
        (2, 'Avokado', 'İçecek', 150::numeric, NULL::integer, ''),
        (3, 'Muzlu Süt', 'İçecek', 120::numeric, NULL::integer, ''),
        (4, 'Portakal Suyu', 'İçecek', 120::numeric, NULL::integer, ''),
        (5, 'Nar Suyu', 'İçecek', 120::numeric, NULL::integer, ''),
        (6, 'Havuç Suyu', 'İçecek', 100::numeric, NULL::integer, ''),
        (7, 'Elma Suyu', 'İçecek', 100::numeric, NULL::integer, ''),
        (8, 'Limonata', 'İçecek', 100::numeric, NULL::integer, ''),
        (9, 'Buzlaç', 'İçecek', 100::numeric, NULL::integer, ''),
        (10, 'Çay', 'İçecek', 25::numeric, NULL::integer, ''),
        (11, 'Türk Kahvesi', 'Kahve', 100::numeric, NULL::integer, ''),
        (12, 'Nescafe', 'İçecek', 80::numeric, NULL::integer, ''),
        (13, 'Sıkma', 'Yemek', 70::numeric, NULL::integer, ''),
        (14, 'Börek', 'Yemek', 100::numeric, NULL::integer, ''),
        (15, 'Patatesli Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (16, 'Ispanaklı Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (17, 'Kaşarlı Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (18, 'Sucuklu Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (19, 'Kaşarlı Sucuklu Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (20, 'Kaşarlı Tost', 'Yemek', 200::numeric, NULL::integer, ''),
        (21, 'Sucuklu Tost', 'Yemek', 200::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Atom (İçecek)', 'İçecek', 120::numeric, NULL::integer, 'Atom'),
        (2, 'Avokado', 'İçecek', 150::numeric, NULL::integer, ''),
        (3, 'Muzlu Süt', 'İçecek', 120::numeric, NULL::integer, ''),
        (4, 'Portakal Suyu', 'İçecek', 120::numeric, NULL::integer, ''),
        (5, 'Nar Suyu', 'İçecek', 120::numeric, NULL::integer, ''),
        (6, 'Havuç Suyu', 'İçecek', 100::numeric, NULL::integer, ''),
        (7, 'Elma Suyu', 'İçecek', 100::numeric, NULL::integer, ''),
        (8, 'Limonata', 'İçecek', 100::numeric, NULL::integer, ''),
        (9, 'Buzlaç', 'İçecek', 100::numeric, NULL::integer, ''),
        (10, 'Çay', 'İçecek', 25::numeric, NULL::integer, ''),
        (11, 'Türk Kahvesi', 'Kahve', 100::numeric, NULL::integer, ''),
        (12, 'Nescafe', 'İçecek', 80::numeric, NULL::integer, ''),
        (13, 'Sıkma', 'Yemek', 70::numeric, NULL::integer, ''),
        (14, 'Börek', 'Yemek', 100::numeric, NULL::integer, ''),
        (15, 'Patatesli Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (16, 'Ispanaklı Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (17, 'Kaşarlı Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (18, 'Sucuklu Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (19, 'Kaşarlı Sucuklu Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (20, 'Kaşarlı Tost', 'Yemek', 200::numeric, NULL::integer, ''),
        (21, 'Sucuklu Tost', 'Yemek', 200::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 27, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Atom (İçecek)', 'İçecek', 120::numeric, NULL::integer, 'Atom'),
        (2, 'Avokado', 'İçecek', 150::numeric, NULL::integer, ''),
        (3, 'Muzlu Süt', 'İçecek', 120::numeric, NULL::integer, ''),
        (4, 'Portakal Suyu', 'İçecek', 120::numeric, NULL::integer, ''),
        (5, 'Nar Suyu', 'İçecek', 120::numeric, NULL::integer, ''),
        (6, 'Havuç Suyu', 'İçecek', 100::numeric, NULL::integer, ''),
        (7, 'Elma Suyu', 'İçecek', 100::numeric, NULL::integer, ''),
        (8, 'Limonata', 'İçecek', 100::numeric, NULL::integer, ''),
        (9, 'Buzlaç', 'İçecek', 100::numeric, NULL::integer, ''),
        (10, 'Çay', 'İçecek', 25::numeric, NULL::integer, ''),
        (11, 'Türk Kahvesi', 'Kahve', 100::numeric, NULL::integer, ''),
        (12, 'Nescafe', 'İçecek', 80::numeric, NULL::integer, ''),
        (13, 'Sıkma', 'Yemek', 70::numeric, NULL::integer, ''),
        (14, 'Börek', 'Yemek', 100::numeric, NULL::integer, ''),
        (15, 'Patatesli Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (16, 'Ispanaklı Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (17, 'Kaşarlı Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (18, 'Sucuklu Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (19, 'Kaşarlı Sucuklu Gözleme', 'Yemek', 200::numeric, NULL::integer, ''),
        (20, 'Kaşarlı Tost', 'Yemek', 200::numeric, NULL::integer, ''),
        (21, 'Sucuklu Tost', 'Yemek', 200::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 27;
    IF n <> 21 THEN
        RAISE EXCEPTION 'Beklenen 21 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Atom Dünyası: 21 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 27
ORDER BY m.id;
