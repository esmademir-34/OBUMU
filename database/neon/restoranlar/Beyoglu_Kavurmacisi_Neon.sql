-- =====================================================================
-- OBUMU - Beyoğlu Kavurmacısı Erdemli menüsü (restaurant_id = 18) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 10 kalem. Kaynak: menü fotoğrafı (13.12.2026). Mercimek Çorbası ve Şişe Fanta fiyatsız (—) olduğu için eklenmedi. Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 18 AND name = 'Beyoğlu Kavurmacısı Erdemli') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 18 Beyoğlu Kavurmacısı Erdemli değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 18) THEN
        RAISE EXCEPTION 'Beyoğlu Kavurmacısı Erdemli için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Et Kavurma', 'Yemek', 500::numeric, NULL::integer, 'Porsiyon Et Kavurma'),
        (2, 'Tavuk Kavurma', 'Yemek', 300::numeric, NULL::integer, 'Porsiyon Tavuk Kavurma'),
        (3, 'Et Kavurma Dürüm', 'Yemek', 350::numeric, NULL::integer, ''),
        (4, 'Tavuk Kavurma Dürüm', 'Yemek', 200::numeric, NULL::integer, ''),
        (5, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (6, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Kutu Fanta'),
        (7, 'Kola', 'İçecek', 50::numeric, NULL::integer, 'Şişe Kola'),
        (8, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (9, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, 'Şalgam (Acılı & Acısız)'),
        (10, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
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
        (1, 'Et Kavurma', 'Yemek', 500::numeric, NULL::integer, 'Porsiyon Et Kavurma'),
        (2, 'Tavuk Kavurma', 'Yemek', 300::numeric, NULL::integer, 'Porsiyon Tavuk Kavurma'),
        (3, 'Et Kavurma Dürüm', 'Yemek', 350::numeric, NULL::integer, ''),
        (4, 'Tavuk Kavurma Dürüm', 'Yemek', 200::numeric, NULL::integer, ''),
        (5, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (6, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Kutu Fanta'),
        (7, 'Kola', 'İçecek', 50::numeric, NULL::integer, 'Şişe Kola'),
        (8, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (9, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, 'Şalgam (Acılı & Acısız)'),
        (10, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Et Kavurma', 'Yemek', 500::numeric, NULL::integer, 'Porsiyon Et Kavurma'),
        (2, 'Tavuk Kavurma', 'Yemek', 300::numeric, NULL::integer, 'Porsiyon Tavuk Kavurma'),
        (3, 'Et Kavurma Dürüm', 'Yemek', 350::numeric, NULL::integer, ''),
        (4, 'Tavuk Kavurma Dürüm', 'Yemek', 200::numeric, NULL::integer, ''),
        (5, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (6, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Kutu Fanta'),
        (7, 'Kola', 'İçecek', 50::numeric, NULL::integer, 'Şişe Kola'),
        (8, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (9, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, 'Şalgam (Acılı & Acısız)'),
        (10, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 18, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Et Kavurma', 'Yemek', 500::numeric, NULL::integer, 'Porsiyon Et Kavurma'),
        (2, 'Tavuk Kavurma', 'Yemek', 300::numeric, NULL::integer, 'Porsiyon Tavuk Kavurma'),
        (3, 'Et Kavurma Dürüm', 'Yemek', 350::numeric, NULL::integer, ''),
        (4, 'Tavuk Kavurma Dürüm', 'Yemek', 200::numeric, NULL::integer, ''),
        (5, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (6, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Kutu Fanta'),
        (7, 'Kola', 'İçecek', 50::numeric, NULL::integer, 'Şişe Kola'),
        (8, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (9, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, 'Şalgam (Acılı & Acısız)'),
        (10, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 18;
    IF n <> 10 THEN
        RAISE EXCEPTION 'Beklenen 10 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Beyoğlu Kavurmacısı Erdemli: 10 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 18
ORDER BY m.id;
