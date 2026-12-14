-- =====================================================================
-- OBUMU - Meşhur Konyalı Çorbacı Ali Usta menüsü (restaurant_id = 14) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 23 kalem. Kaynak: 2 menü fotoğrafı (13.12.2026). Sulu yemek bölümündeki dönerlerin tavuk/et olduğu bilinmiyor -> menüdeki adlarıyla. Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 14 AND name = 'Meşhur Konyalı Çorbacı Ali Usta') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 14 Meşhur Konyalı Çorbacı Ali Usta değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 14) THEN
        RAISE EXCEPTION 'Meşhur Konyalı Çorbacı Ali Usta için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (2, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (3, 'Tavuk Çorbası', 'Çorba', 180::numeric, NULL::integer, ''),
        (4, 'İşkembe Çorbası', 'Çorba', 350::numeric, NULL::integer, ''),
        (5, 'Kavurma Servis', 'Yemek', 500::numeric, NULL::integer, 'Kavurma Servis (Pilav + Salata)'),
        (6, 'Et Haşlama Servis', 'Yemek', 500::numeric, NULL::integer, 'Et Haşlama Servis (Pilav + Salata)'),
        (7, 'Sulu Yemek + Pilav + Salata', 'Menü', 300::numeric, NULL::integer, 'Sulu Yemek Çeşitleri (Pilav + Salata)'),
        (8, 'Pilav Üstü Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (9, 'Sade Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (10, 'İskender Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (11, 'Et Döner Porsiyon', 'Döner', 500::numeric, NULL::integer, 'Et Döner Servis'),
        (12, 'Et Döner Dürüm', 'Döner', 250::numeric, NULL::integer, ''),
        (13, 'Et İskender', 'Döner', 500::numeric, NULL::integer, 'İskender'),
        (14, 'Sade Pilav', 'Yemek', 50::numeric, NULL::integer, 'Tek Pilav'),
        (15, 'Tek Salata', 'Salata', 50::numeric, NULL::integer, ''),
        (16, 'Yoğurt', 'Meze', 50::numeric, NULL::integer, 'Tek Yoğurt'),
        (17, 'Cacık', 'Meze', 50::numeric, NULL::integer, 'Tek Cacık'),
        (18, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (19, 'Fanta', 'İçecek', 70::numeric, NULL::integer, 'Kutu Fanta'),
        (20, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, 'Şalgam Çeşitleri'),
        (21, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Kapalı Ayran'),
        (22, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (23, 'Su', 'İçecek', 10::numeric, NULL::integer, '')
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
        (1, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (2, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (3, 'Tavuk Çorbası', 'Çorba', 180::numeric, NULL::integer, ''),
        (4, 'İşkembe Çorbası', 'Çorba', 350::numeric, NULL::integer, ''),
        (5, 'Kavurma Servis', 'Yemek', 500::numeric, NULL::integer, 'Kavurma Servis (Pilav + Salata)'),
        (6, 'Et Haşlama Servis', 'Yemek', 500::numeric, NULL::integer, 'Et Haşlama Servis (Pilav + Salata)'),
        (7, 'Sulu Yemek + Pilav + Salata', 'Menü', 300::numeric, NULL::integer, 'Sulu Yemek Çeşitleri (Pilav + Salata)'),
        (8, 'Pilav Üstü Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (9, 'Sade Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (10, 'İskender Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (11, 'Et Döner Porsiyon', 'Döner', 500::numeric, NULL::integer, 'Et Döner Servis'),
        (12, 'Et Döner Dürüm', 'Döner', 250::numeric, NULL::integer, ''),
        (13, 'Et İskender', 'Döner', 500::numeric, NULL::integer, 'İskender'),
        (14, 'Sade Pilav', 'Yemek', 50::numeric, NULL::integer, 'Tek Pilav'),
        (15, 'Tek Salata', 'Salata', 50::numeric, NULL::integer, ''),
        (16, 'Yoğurt', 'Meze', 50::numeric, NULL::integer, 'Tek Yoğurt'),
        (17, 'Cacık', 'Meze', 50::numeric, NULL::integer, 'Tek Cacık'),
        (18, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (19, 'Fanta', 'İçecek', 70::numeric, NULL::integer, 'Kutu Fanta'),
        (20, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, 'Şalgam Çeşitleri'),
        (21, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Kapalı Ayran'),
        (22, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (23, 'Su', 'İçecek', 10::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (2, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (3, 'Tavuk Çorbası', 'Çorba', 180::numeric, NULL::integer, ''),
        (4, 'İşkembe Çorbası', 'Çorba', 350::numeric, NULL::integer, ''),
        (5, 'Kavurma Servis', 'Yemek', 500::numeric, NULL::integer, 'Kavurma Servis (Pilav + Salata)'),
        (6, 'Et Haşlama Servis', 'Yemek', 500::numeric, NULL::integer, 'Et Haşlama Servis (Pilav + Salata)'),
        (7, 'Sulu Yemek + Pilav + Salata', 'Menü', 300::numeric, NULL::integer, 'Sulu Yemek Çeşitleri (Pilav + Salata)'),
        (8, 'Pilav Üstü Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (9, 'Sade Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (10, 'İskender Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (11, 'Et Döner Porsiyon', 'Döner', 500::numeric, NULL::integer, 'Et Döner Servis'),
        (12, 'Et Döner Dürüm', 'Döner', 250::numeric, NULL::integer, ''),
        (13, 'Et İskender', 'Döner', 500::numeric, NULL::integer, 'İskender'),
        (14, 'Sade Pilav', 'Yemek', 50::numeric, NULL::integer, 'Tek Pilav'),
        (15, 'Tek Salata', 'Salata', 50::numeric, NULL::integer, ''),
        (16, 'Yoğurt', 'Meze', 50::numeric, NULL::integer, 'Tek Yoğurt'),
        (17, 'Cacık', 'Meze', 50::numeric, NULL::integer, 'Tek Cacık'),
        (18, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (19, 'Fanta', 'İçecek', 70::numeric, NULL::integer, 'Kutu Fanta'),
        (20, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, 'Şalgam Çeşitleri'),
        (21, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Kapalı Ayran'),
        (22, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (23, 'Su', 'İçecek', 10::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 14, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (2, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (3, 'Tavuk Çorbası', 'Çorba', 180::numeric, NULL::integer, ''),
        (4, 'İşkembe Çorbası', 'Çorba', 350::numeric, NULL::integer, ''),
        (5, 'Kavurma Servis', 'Yemek', 500::numeric, NULL::integer, 'Kavurma Servis (Pilav + Salata)'),
        (6, 'Et Haşlama Servis', 'Yemek', 500::numeric, NULL::integer, 'Et Haşlama Servis (Pilav + Salata)'),
        (7, 'Sulu Yemek + Pilav + Salata', 'Menü', 300::numeric, NULL::integer, 'Sulu Yemek Çeşitleri (Pilav + Salata)'),
        (8, 'Pilav Üstü Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (9, 'Sade Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (10, 'İskender Döner', 'Döner', 500::numeric, NULL::integer, ''),
        (11, 'Et Döner Porsiyon', 'Döner', 500::numeric, NULL::integer, 'Et Döner Servis'),
        (12, 'Et Döner Dürüm', 'Döner', 250::numeric, NULL::integer, ''),
        (13, 'Et İskender', 'Döner', 500::numeric, NULL::integer, 'İskender'),
        (14, 'Sade Pilav', 'Yemek', 50::numeric, NULL::integer, 'Tek Pilav'),
        (15, 'Tek Salata', 'Salata', 50::numeric, NULL::integer, ''),
        (16, 'Yoğurt', 'Meze', 50::numeric, NULL::integer, 'Tek Yoğurt'),
        (17, 'Cacık', 'Meze', 50::numeric, NULL::integer, 'Tek Cacık'),
        (18, 'Kola', 'İçecek', 70::numeric, NULL::integer, 'Kutu Kola'),
        (19, 'Fanta', 'İçecek', 70::numeric, NULL::integer, 'Kutu Fanta'),
        (20, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, 'Şalgam Çeşitleri'),
        (21, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Kapalı Ayran'),
        (22, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (23, 'Su', 'İçecek', 10::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 14;
    IF n <> 23 THEN
        RAISE EXCEPTION 'Beklenen 23 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Meşhur Konyalı Çorbacı Ali Usta: 23 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 14
ORDER BY m.id;
