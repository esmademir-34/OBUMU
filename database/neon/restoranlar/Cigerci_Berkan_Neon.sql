-- =====================================================================
-- OBUMU - Ciğerci Berkan menüsü (restaurant_id = 13) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 10 kalem. Kaynak: işletmeden telefonla alınan fiyatlar, Açelya (13.12.2026). Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 13 AND name = 'Ciğerci Berkan') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 13 Ciğerci Berkan değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 13) THEN
        RAISE EXCEPTION 'Ciğerci Berkan için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Adana Kebap Servis', 'Izgara', 600::numeric, NULL::integer, 'Adana Servis'),
        (2, 'Ciğer Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (3, 'Kuşbaşı Porsiyon', 'Izgara', 600::numeric, NULL::integer, 'Kuşbaşı Servis'),
        (4, 'Tavuk Şiş Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Şiş'),
        (5, 'Adana Kebap Dürüm', 'Izgara', 300::numeric, NULL::integer, 'Adana Dürüm'),
        (6, 'Ciğer Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (7, 'Tavuk Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (8, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (9, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (10, 'Gazlı İçecekler', 'İçecek', 80::numeric, NULL::integer, '')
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
        (1, 'Adana Kebap Servis', 'Izgara', 600::numeric, NULL::integer, 'Adana Servis'),
        (2, 'Ciğer Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (3, 'Kuşbaşı Porsiyon', 'Izgara', 600::numeric, NULL::integer, 'Kuşbaşı Servis'),
        (4, 'Tavuk Şiş Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Şiş'),
        (5, 'Adana Kebap Dürüm', 'Izgara', 300::numeric, NULL::integer, 'Adana Dürüm'),
        (6, 'Ciğer Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (7, 'Tavuk Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (8, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (9, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (10, 'Gazlı İçecekler', 'İçecek', 80::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Adana Kebap Servis', 'Izgara', 600::numeric, NULL::integer, 'Adana Servis'),
        (2, 'Ciğer Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (3, 'Kuşbaşı Porsiyon', 'Izgara', 600::numeric, NULL::integer, 'Kuşbaşı Servis'),
        (4, 'Tavuk Şiş Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Şiş'),
        (5, 'Adana Kebap Dürüm', 'Izgara', 300::numeric, NULL::integer, 'Adana Dürüm'),
        (6, 'Ciğer Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (7, 'Tavuk Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (8, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (9, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (10, 'Gazlı İçecekler', 'İçecek', 80::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 13, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Adana Kebap Servis', 'Izgara', 600::numeric, NULL::integer, 'Adana Servis'),
        (2, 'Ciğer Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (3, 'Kuşbaşı Porsiyon', 'Izgara', 600::numeric, NULL::integer, 'Kuşbaşı Servis'),
        (4, 'Tavuk Şiş Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Şiş'),
        (5, 'Adana Kebap Dürüm', 'Izgara', 300::numeric, NULL::integer, 'Adana Dürüm'),
        (6, 'Ciğer Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (7, 'Tavuk Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (8, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (9, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (10, 'Gazlı İçecekler', 'İçecek', 80::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 13;
    IF n <> 10 THEN
        RAISE EXCEPTION 'Beklenen 10 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Ciğerci Berkan: 10 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 13
ORDER BY m.id;
