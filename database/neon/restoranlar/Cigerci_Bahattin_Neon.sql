-- =====================================================================
-- OBUMU - Ciğerci Bahattin menüsü (restaurant_id = 10) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 16 kalem. Kaynak: QR menü https://menu.dotorganizereklam.com/cigercibahattin (14.12.2026). Mumbar menüde Çorbalar bölümünde, menüdeki adıyla girildi. Gramaj yok -> grams NULL.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 10 AND name = 'Ciğerci Bahattin') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 10 Ciğerci Bahattin değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 10) THEN
        RAISE EXCEPTION 'Ciğerci Bahattin için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Ciğer Servis', 'Izgara', 700::numeric, NULL::integer, 'Ciğer'),
        (2, 'Adana Kebap Servis', 'Izgara', 750::numeric, NULL::integer, 'Adana Kebabı'),
        (3, 'Kuşbaşı Porsiyon', 'Izgara', 750::numeric, NULL::integer, 'Kuşbaşı'),
        (4, 'Tavuk Şiş Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Şiş'),
        (5, 'Kanat Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Kanat'),
        (6, 'Ciğer Dürüm', 'Izgara', 350::numeric, NULL::integer, ''),
        (7, 'Adana Kebap Dürüm', 'Izgara', 350::numeric, NULL::integer, 'Adana Dürüm'),
        (8, 'Kuşbaşı Dürüm', 'Izgara', 350::numeric, NULL::integer, ''),
        (9, 'Tavuk Şiş Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (10, 'Gazlı İçecekler', 'İçecek', 100::numeric, NULL::integer, 'Gazlı İçecekler (Cola, Fanta, Sprite)'),
        (11, 'Ayran', 'İçecek', 80::numeric, NULL::integer, ''),
        (12, 'Şalgam', 'İçecek', 80::numeric, NULL::integer, ''),
        (13, 'Su', 'İçecek', 30::numeric, NULL::integer, ''),
        (14, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, 'Kelle Paça'),
        (15, 'Mercimek Çorbası', 'Çorba', 200::numeric, NULL::integer, ''),
        (16, 'Mumbar', 'Çorba', 500::numeric, NULL::integer, '')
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
        (1, 'Ciğer Servis', 'Izgara', 700::numeric, NULL::integer, 'Ciğer'),
        (2, 'Adana Kebap Servis', 'Izgara', 750::numeric, NULL::integer, 'Adana Kebabı'),
        (3, 'Kuşbaşı Porsiyon', 'Izgara', 750::numeric, NULL::integer, 'Kuşbaşı'),
        (4, 'Tavuk Şiş Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Şiş'),
        (5, 'Kanat Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Kanat'),
        (6, 'Ciğer Dürüm', 'Izgara', 350::numeric, NULL::integer, ''),
        (7, 'Adana Kebap Dürüm', 'Izgara', 350::numeric, NULL::integer, 'Adana Dürüm'),
        (8, 'Kuşbaşı Dürüm', 'Izgara', 350::numeric, NULL::integer, ''),
        (9, 'Tavuk Şiş Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (10, 'Gazlı İçecekler', 'İçecek', 100::numeric, NULL::integer, 'Gazlı İçecekler (Cola, Fanta, Sprite)'),
        (11, 'Ayran', 'İçecek', 80::numeric, NULL::integer, ''),
        (12, 'Şalgam', 'İçecek', 80::numeric, NULL::integer, ''),
        (13, 'Su', 'İçecek', 30::numeric, NULL::integer, ''),
        (14, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, 'Kelle Paça'),
        (15, 'Mercimek Çorbası', 'Çorba', 200::numeric, NULL::integer, ''),
        (16, 'Mumbar', 'Çorba', 500::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Ciğer Servis', 'Izgara', 700::numeric, NULL::integer, 'Ciğer'),
        (2, 'Adana Kebap Servis', 'Izgara', 750::numeric, NULL::integer, 'Adana Kebabı'),
        (3, 'Kuşbaşı Porsiyon', 'Izgara', 750::numeric, NULL::integer, 'Kuşbaşı'),
        (4, 'Tavuk Şiş Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Şiş'),
        (5, 'Kanat Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Kanat'),
        (6, 'Ciğer Dürüm', 'Izgara', 350::numeric, NULL::integer, ''),
        (7, 'Adana Kebap Dürüm', 'Izgara', 350::numeric, NULL::integer, 'Adana Dürüm'),
        (8, 'Kuşbaşı Dürüm', 'Izgara', 350::numeric, NULL::integer, ''),
        (9, 'Tavuk Şiş Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (10, 'Gazlı İçecekler', 'İçecek', 100::numeric, NULL::integer, 'Gazlı İçecekler (Cola, Fanta, Sprite)'),
        (11, 'Ayran', 'İçecek', 80::numeric, NULL::integer, ''),
        (12, 'Şalgam', 'İçecek', 80::numeric, NULL::integer, ''),
        (13, 'Su', 'İçecek', 30::numeric, NULL::integer, ''),
        (14, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, 'Kelle Paça'),
        (15, 'Mercimek Çorbası', 'Çorba', 200::numeric, NULL::integer, ''),
        (16, 'Mumbar', 'Çorba', 500::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 10, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Ciğer Servis', 'Izgara', 700::numeric, NULL::integer, 'Ciğer'),
        (2, 'Adana Kebap Servis', 'Izgara', 750::numeric, NULL::integer, 'Adana Kebabı'),
        (3, 'Kuşbaşı Porsiyon', 'Izgara', 750::numeric, NULL::integer, 'Kuşbaşı'),
        (4, 'Tavuk Şiş Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Şiş'),
        (5, 'Kanat Servis', 'Izgara', 600::numeric, NULL::integer, 'Tavuk Kanat'),
        (6, 'Ciğer Dürüm', 'Izgara', 350::numeric, NULL::integer, ''),
        (7, 'Adana Kebap Dürüm', 'Izgara', 350::numeric, NULL::integer, 'Adana Dürüm'),
        (8, 'Kuşbaşı Dürüm', 'Izgara', 350::numeric, NULL::integer, ''),
        (9, 'Tavuk Şiş Dürüm', 'Izgara', 300::numeric, NULL::integer, ''),
        (10, 'Gazlı İçecekler', 'İçecek', 100::numeric, NULL::integer, 'Gazlı İçecekler (Cola, Fanta, Sprite)'),
        (11, 'Ayran', 'İçecek', 80::numeric, NULL::integer, ''),
        (12, 'Şalgam', 'İçecek', 80::numeric, NULL::integer, ''),
        (13, 'Su', 'İçecek', 30::numeric, NULL::integer, ''),
        (14, 'Paça Çorbası', 'Çorba', 300::numeric, NULL::integer, 'Kelle Paça'),
        (15, 'Mercimek Çorbası', 'Çorba', 200::numeric, NULL::integer, ''),
        (16, 'Mumbar', 'Çorba', 500::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 10;
    IF n <> 16 THEN
        RAISE EXCEPTION 'Beklenen 16 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Ciğerci Bahattin: 16 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 10
ORDER BY m.id;
