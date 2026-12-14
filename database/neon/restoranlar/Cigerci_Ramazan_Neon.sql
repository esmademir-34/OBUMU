-- =====================================================================
-- OBUMU - Ciğerci Ramazan menüsü (restaurant_id = 2) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 25 kalem. Kaynak: Açelya'nın yazılı menüsü (13.12.2026). Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 2 AND name = 'Ciğerci Ramazan') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 2 Ciğerci Ramazan değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 2) THEN
        RAISE EXCEPTION 'Ciğerci Ramazan için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Et Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (2, 'Ciğer Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (3, 'Kebap Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (4, 'Tavuk Servis', 'Izgara', 570::numeric, NULL::integer, ''),
        (5, 'Kanat Servis', 'Izgara', 570::numeric, NULL::integer, ''),
        (6, 'Yürek Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (7, 'Et Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (8, 'Kebap Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (9, 'Ciğer Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (10, 'Tavuk Dürüm', 'Izgara', 270::numeric, NULL::integer, ''),
        (11, 'Yürek Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (12, 'Et Tantuni', 'Tantuni', 290::numeric, NULL::integer, ''),
        (13, 'Et Tantuni (Somun)', 'Tantuni', 310::numeric, NULL::integer, ''),
        (14, 'Yoğurtlu Et Tantuni', 'Tantuni', 320::numeric, NULL::integer, ''),
        (15, 'Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (16, 'Tavuk Tantuni (Somun)', 'Tantuni', 220::numeric, NULL::integer, ''),
        (17, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 230::numeric, NULL::integer, ''),
        (18, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (19, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (20, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (21, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (22, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (23, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (24, 'Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (25, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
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
        (1, 'Et Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (2, 'Ciğer Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (3, 'Kebap Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (4, 'Tavuk Servis', 'Izgara', 570::numeric, NULL::integer, ''),
        (5, 'Kanat Servis', 'Izgara', 570::numeric, NULL::integer, ''),
        (6, 'Yürek Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (7, 'Et Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (8, 'Kebap Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (9, 'Ciğer Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (10, 'Tavuk Dürüm', 'Izgara', 270::numeric, NULL::integer, ''),
        (11, 'Yürek Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (12, 'Et Tantuni', 'Tantuni', 290::numeric, NULL::integer, ''),
        (13, 'Et Tantuni (Somun)', 'Tantuni', 310::numeric, NULL::integer, ''),
        (14, 'Yoğurtlu Et Tantuni', 'Tantuni', 320::numeric, NULL::integer, ''),
        (15, 'Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (16, 'Tavuk Tantuni (Somun)', 'Tantuni', 220::numeric, NULL::integer, ''),
        (17, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 230::numeric, NULL::integer, ''),
        (18, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (19, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (20, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (21, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (22, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (23, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (24, 'Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (25, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Et Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (2, 'Ciğer Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (3, 'Kebap Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (4, 'Tavuk Servis', 'Izgara', 570::numeric, NULL::integer, ''),
        (5, 'Kanat Servis', 'Izgara', 570::numeric, NULL::integer, ''),
        (6, 'Yürek Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (7, 'Et Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (8, 'Kebap Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (9, 'Ciğer Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (10, 'Tavuk Dürüm', 'Izgara', 270::numeric, NULL::integer, ''),
        (11, 'Yürek Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (12, 'Et Tantuni', 'Tantuni', 290::numeric, NULL::integer, ''),
        (13, 'Et Tantuni (Somun)', 'Tantuni', 310::numeric, NULL::integer, ''),
        (14, 'Yoğurtlu Et Tantuni', 'Tantuni', 320::numeric, NULL::integer, ''),
        (15, 'Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (16, 'Tavuk Tantuni (Somun)', 'Tantuni', 220::numeric, NULL::integer, ''),
        (17, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 230::numeric, NULL::integer, ''),
        (18, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (19, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (20, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (21, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (22, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (23, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (24, 'Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (25, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 2, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Et Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (2, 'Ciğer Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (3, 'Kebap Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (4, 'Tavuk Servis', 'Izgara', 570::numeric, NULL::integer, ''),
        (5, 'Kanat Servis', 'Izgara', 570::numeric, NULL::integer, ''),
        (6, 'Yürek Servis', 'Izgara', 600::numeric, NULL::integer, ''),
        (7, 'Et Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (8, 'Kebap Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (9, 'Ciğer Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (10, 'Tavuk Dürüm', 'Izgara', 270::numeric, NULL::integer, ''),
        (11, 'Yürek Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (12, 'Et Tantuni', 'Tantuni', 290::numeric, NULL::integer, ''),
        (13, 'Et Tantuni (Somun)', 'Tantuni', 310::numeric, NULL::integer, ''),
        (14, 'Yoğurtlu Et Tantuni', 'Tantuni', 320::numeric, NULL::integer, ''),
        (15, 'Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (16, 'Tavuk Tantuni (Somun)', 'Tantuni', 220::numeric, NULL::integer, ''),
        (17, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 230::numeric, NULL::integer, ''),
        (18, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, ''),
        (19, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (20, 'Kola', 'İçecek', 80::numeric, NULL::integer, ''),
        (21, 'Ayran', 'İçecek', 50::numeric, NULL::integer, ''),
        (22, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (23, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (24, 'Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (25, 'Su', 'İçecek', 20::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 2;
    IF n <> 25 THEN
        RAISE EXCEPTION 'Beklenen 25 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Ciğerci Ramazan: 25 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 2
ORDER BY m.id;
