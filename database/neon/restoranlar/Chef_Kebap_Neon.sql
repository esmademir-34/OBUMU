-- =====================================================================
-- OBUMU - Chef Kebap & Kaburga & Büryan menüsü (restaurant_id = 11) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 28 kalem. Kaynak: menü fotoğrafı (13.12.2026). Fiyatı çizgili ürünler (Kuzu Sarma, Yağlı Kara, Et Pirzola) ve yansıma yüzünden okunamayan içecekler girilmedi. Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 11 AND name = 'Chef Kebap & Kaburga & Büryan') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 11 Chef Kebap & Kaburga & Büryan değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 11) THEN
        RAISE EXCEPTION 'Chef Kebap & Kaburga & Büryan için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, 'Mercimek'),
        (2, 'Adana Kebap Dürüm', 'Izgara', 280::numeric, NULL::integer, 'Adana Dürüm'),
        (3, 'Dili Dışarda Adana Dürüm', 'Izgara', 400::numeric, NULL::integer, ''),
        (4, 'Kuşbaşı Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (5, 'Kaburga Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (6, 'Ciğer Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (7, 'Tavuk Dürüm', 'Izgara', 210::numeric, NULL::integer, ''),
        (8, 'Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (9, 'Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (10, 'Yoğurtlu Et Tantuni', 'Tantuni', 350::numeric, NULL::integer, ''),
        (11, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (12, 'Adana Kebap Servis', 'Izgara', 500::numeric, NULL::integer, 'Adana Kebap'),
        (13, 'Kemiksiz Kaburga', 'Izgara', 500::numeric, NULL::integer, ''),
        (14, 'Çöp Şiş', 'Izgara', 500::numeric, NULL::integer, ''),
        (15, 'Ciğer Servis', 'Izgara', 500::numeric, NULL::integer, 'Kuzu Ciğer'),
        (16, 'Kemiksiz Tavuk Kanat', 'Izgara', 500::numeric, NULL::integer, 'Kanat Kemiksiz Tavuk'),
        (17, 'Kaz Başı', 'Izgara', 580::numeric, NULL::integer, ''),
        (18, 'Beyti Sarma', 'Izgara', 600::numeric, NULL::integer, ''),
        (19, 'Lokum', 'Izgara', 600::numeric, NULL::integer, ''),
        (20, 'Karışık Izgara', 'Izgara', 600::numeric, NULL::integer, ''),
        (21, 'Büryan', 'Izgara', 580::numeric, NULL::integer, ''),
        (22, 'Et Güveç', 'Yemek', 600::numeric, NULL::integer, ''),
        (23, 'Tavuk Güveç', 'Yemek', 500::numeric, NULL::integer, ''),
        (24, 'Sac Kavurma', 'Yemek', 600::numeric, NULL::integer, ''),
        (25, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola'),
        (26, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (27, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (28, 'Soda', 'İçecek', 50::numeric, NULL::integer, '')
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
        (1, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, 'Mercimek'),
        (2, 'Adana Kebap Dürüm', 'Izgara', 280::numeric, NULL::integer, 'Adana Dürüm'),
        (3, 'Dili Dışarda Adana Dürüm', 'Izgara', 400::numeric, NULL::integer, ''),
        (4, 'Kuşbaşı Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (5, 'Kaburga Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (6, 'Ciğer Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (7, 'Tavuk Dürüm', 'Izgara', 210::numeric, NULL::integer, ''),
        (8, 'Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (9, 'Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (10, 'Yoğurtlu Et Tantuni', 'Tantuni', 350::numeric, NULL::integer, ''),
        (11, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (12, 'Adana Kebap Servis', 'Izgara', 500::numeric, NULL::integer, 'Adana Kebap'),
        (13, 'Kemiksiz Kaburga', 'Izgara', 500::numeric, NULL::integer, ''),
        (14, 'Çöp Şiş', 'Izgara', 500::numeric, NULL::integer, ''),
        (15, 'Ciğer Servis', 'Izgara', 500::numeric, NULL::integer, 'Kuzu Ciğer'),
        (16, 'Kemiksiz Tavuk Kanat', 'Izgara', 500::numeric, NULL::integer, 'Kanat Kemiksiz Tavuk'),
        (17, 'Kaz Başı', 'Izgara', 580::numeric, NULL::integer, ''),
        (18, 'Beyti Sarma', 'Izgara', 600::numeric, NULL::integer, ''),
        (19, 'Lokum', 'Izgara', 600::numeric, NULL::integer, ''),
        (20, 'Karışık Izgara', 'Izgara', 600::numeric, NULL::integer, ''),
        (21, 'Büryan', 'Izgara', 580::numeric, NULL::integer, ''),
        (22, 'Et Güveç', 'Yemek', 600::numeric, NULL::integer, ''),
        (23, 'Tavuk Güveç', 'Yemek', 500::numeric, NULL::integer, ''),
        (24, 'Sac Kavurma', 'Yemek', 600::numeric, NULL::integer, ''),
        (25, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola'),
        (26, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (27, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (28, 'Soda', 'İçecek', 50::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, 'Mercimek'),
        (2, 'Adana Kebap Dürüm', 'Izgara', 280::numeric, NULL::integer, 'Adana Dürüm'),
        (3, 'Dili Dışarda Adana Dürüm', 'Izgara', 400::numeric, NULL::integer, ''),
        (4, 'Kuşbaşı Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (5, 'Kaburga Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (6, 'Ciğer Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (7, 'Tavuk Dürüm', 'Izgara', 210::numeric, NULL::integer, ''),
        (8, 'Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (9, 'Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (10, 'Yoğurtlu Et Tantuni', 'Tantuni', 350::numeric, NULL::integer, ''),
        (11, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (12, 'Adana Kebap Servis', 'Izgara', 500::numeric, NULL::integer, 'Adana Kebap'),
        (13, 'Kemiksiz Kaburga', 'Izgara', 500::numeric, NULL::integer, ''),
        (14, 'Çöp Şiş', 'Izgara', 500::numeric, NULL::integer, ''),
        (15, 'Ciğer Servis', 'Izgara', 500::numeric, NULL::integer, 'Kuzu Ciğer'),
        (16, 'Kemiksiz Tavuk Kanat', 'Izgara', 500::numeric, NULL::integer, 'Kanat Kemiksiz Tavuk'),
        (17, 'Kaz Başı', 'Izgara', 580::numeric, NULL::integer, ''),
        (18, 'Beyti Sarma', 'Izgara', 600::numeric, NULL::integer, ''),
        (19, 'Lokum', 'Izgara', 600::numeric, NULL::integer, ''),
        (20, 'Karışık Izgara', 'Izgara', 600::numeric, NULL::integer, ''),
        (21, 'Büryan', 'Izgara', 580::numeric, NULL::integer, ''),
        (22, 'Et Güveç', 'Yemek', 600::numeric, NULL::integer, ''),
        (23, 'Tavuk Güveç', 'Yemek', 500::numeric, NULL::integer, ''),
        (24, 'Sac Kavurma', 'Yemek', 600::numeric, NULL::integer, ''),
        (25, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola'),
        (26, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (27, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (28, 'Soda', 'İçecek', 50::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 11, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, 'Mercimek'),
        (2, 'Adana Kebap Dürüm', 'Izgara', 280::numeric, NULL::integer, 'Adana Dürüm'),
        (3, 'Dili Dışarda Adana Dürüm', 'Izgara', 400::numeric, NULL::integer, ''),
        (4, 'Kuşbaşı Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (5, 'Kaburga Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (6, 'Ciğer Dürüm', 'Izgara', 280::numeric, NULL::integer, ''),
        (7, 'Tavuk Dürüm', 'Izgara', 210::numeric, NULL::integer, ''),
        (8, 'Et Tantuni', 'Tantuni', 300::numeric, NULL::integer, ''),
        (9, 'Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (10, 'Yoğurtlu Et Tantuni', 'Tantuni', 350::numeric, NULL::integer, ''),
        (11, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 250::numeric, NULL::integer, ''),
        (12, 'Adana Kebap Servis', 'Izgara', 500::numeric, NULL::integer, 'Adana Kebap'),
        (13, 'Kemiksiz Kaburga', 'Izgara', 500::numeric, NULL::integer, ''),
        (14, 'Çöp Şiş', 'Izgara', 500::numeric, NULL::integer, ''),
        (15, 'Ciğer Servis', 'Izgara', 500::numeric, NULL::integer, 'Kuzu Ciğer'),
        (16, 'Kemiksiz Tavuk Kanat', 'Izgara', 500::numeric, NULL::integer, 'Kanat Kemiksiz Tavuk'),
        (17, 'Kaz Başı', 'Izgara', 580::numeric, NULL::integer, ''),
        (18, 'Beyti Sarma', 'Izgara', 600::numeric, NULL::integer, ''),
        (19, 'Lokum', 'Izgara', 600::numeric, NULL::integer, ''),
        (20, 'Karışık Izgara', 'Izgara', 600::numeric, NULL::integer, ''),
        (21, 'Büryan', 'Izgara', 580::numeric, NULL::integer, ''),
        (22, 'Et Güveç', 'Yemek', 600::numeric, NULL::integer, ''),
        (23, 'Tavuk Güveç', 'Yemek', 500::numeric, NULL::integer, ''),
        (24, 'Sac Kavurma', 'Yemek', 600::numeric, NULL::integer, ''),
        (25, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola'),
        (26, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (27, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (28, 'Soda', 'İçecek', 50::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 11;
    IF n <> 28 THEN
        RAISE EXCEPTION 'Beklenen 28 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Chef Kebap & Kaburga & Büryan: 28 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 11
ORDER BY m.id;
