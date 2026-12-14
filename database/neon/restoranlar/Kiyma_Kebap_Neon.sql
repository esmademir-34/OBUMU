-- =====================================================================
-- OBUMU - Kıyma Kebap Restaurant menüsü (restaurant_id = 25) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 28 kalem. Kaynak: menü görseli (13.12.2026). Gramajlar menüde yazılı. İkram edilen garnitürler (salata, ezme, çay vb.) fiyatsız olduğu için girilmedi.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 25 AND name = 'Kıyma Kebap Restaurant') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 25 Kıyma Kebap Restaurant değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 25) THEN
        RAISE EXCEPTION 'Kıyma Kebap Restaurant için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Kıyma Porsiyon', 'Izgara', 580::numeric, 150::integer, 'Kıyma Porsiyon (Tek)'),
        (2, 'Kıyma Porsiyon', 'Izgara', 675::numeric, 225::integer, 'Kıyma Porsiyon (1,5)'),
        (3, 'Ciğer Servis', 'Izgara', 600::numeric, 200::integer, 'Ciğer Porsiyon (Tek)'),
        (4, 'Ciğer Servis', 'Izgara', 700::numeric, 300::integer, 'Ciğer Porsiyon (1,5)'),
        (5, 'Kuşbaşı Porsiyon', 'Izgara', 600::numeric, 190::integer, 'Kuşbaşı Porsiyon (Tek)'),
        (6, 'Kuşbaşı Porsiyon', 'Izgara', 700::numeric, 280::integer, 'Kuşbaşı Porsiyon (1,5)'),
        (7, 'Y. Kara Porsiyon', 'Izgara', 800::numeric, 230::integer, 'Y. Kara Porsiyon (Tek)'),
        (8, 'Kaburga Porsiyon', 'Izgara', 600::numeric, 180::integer, 'Kaburga Porsiyon (Tek)'),
        (9, 'Kaburga Porsiyon', 'Izgara', 700::numeric, 250::integer, 'Kaburga Porsiyon (1,5)'),
        (10, 'Tavuk Şiş Servis', 'Izgara', 450::numeric, 220::integer, 'Tavuk Şiş Porsiyon (Tek)'),
        (11, 'Tavuk Şiş Servis', 'Izgara', 550::numeric, 330::integer, 'Tavuk Şiş Porsiyon (1,5)'),
        (12, 'Kanat Servis', 'Izgara', 460::numeric, 250::integer, 'Kanat Porsiyon (Tek)'),
        (13, 'Kanat Servis', 'Izgara', 580::numeric, 370::integer, 'Kanat Porsiyon (1,5)'),
        (14, 'Kıyma Dürüm', 'Izgara', 250::numeric, 90::integer, ''),
        (15, 'Kuşbaşı Dürüm', 'Izgara', 280::numeric, 90::integer, ''),
        (16, 'Kaburga Dürüm', 'Izgara', 280::numeric, 100::integer, ''),
        (17, 'Ciğer Dürüm', 'Izgara', 320::numeric, 100::integer, ''),
        (18, 'Tavuk Şiş Dürüm', 'Izgara', 220::numeric, 150::integer, ''),
        (19, 'Kola', 'İçecek', 90::numeric, NULL::integer, 'Kutu Kola'),
        (20, 'Fanta', 'İçecek', 90::numeric, NULL::integer, 'Kutu Fanta'),
        (21, 'Sprite', 'İçecek', 90::numeric, NULL::integer, 'Kutu Sprite'),
        (22, 'Kola', 'İçecek', 65::numeric, NULL::integer, 'Şişe Kola'),
        (23, 'Fanta', 'İçecek', 65::numeric, NULL::integer, 'Şişe Fanta'),
        (24, 'Sprite', 'İçecek', 65::numeric, NULL::integer, 'Şişe Sprite'),
        (25, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (26, 'Ayran', 'İçecek', 65::numeric, NULL::integer, 'Ayran'),
        (27, 'Su', 'İçecek', 40::numeric, NULL::integer, ''),
        (28, 'Şalgam', 'İçecek', 65::numeric, NULL::integer, '')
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
        (1, 'Kıyma Porsiyon', 'Izgara', 580::numeric, 150::integer, 'Kıyma Porsiyon (Tek)'),
        (2, 'Kıyma Porsiyon', 'Izgara', 675::numeric, 225::integer, 'Kıyma Porsiyon (1,5)'),
        (3, 'Ciğer Servis', 'Izgara', 600::numeric, 200::integer, 'Ciğer Porsiyon (Tek)'),
        (4, 'Ciğer Servis', 'Izgara', 700::numeric, 300::integer, 'Ciğer Porsiyon (1,5)'),
        (5, 'Kuşbaşı Porsiyon', 'Izgara', 600::numeric, 190::integer, 'Kuşbaşı Porsiyon (Tek)'),
        (6, 'Kuşbaşı Porsiyon', 'Izgara', 700::numeric, 280::integer, 'Kuşbaşı Porsiyon (1,5)'),
        (7, 'Y. Kara Porsiyon', 'Izgara', 800::numeric, 230::integer, 'Y. Kara Porsiyon (Tek)'),
        (8, 'Kaburga Porsiyon', 'Izgara', 600::numeric, 180::integer, 'Kaburga Porsiyon (Tek)'),
        (9, 'Kaburga Porsiyon', 'Izgara', 700::numeric, 250::integer, 'Kaburga Porsiyon (1,5)'),
        (10, 'Tavuk Şiş Servis', 'Izgara', 450::numeric, 220::integer, 'Tavuk Şiş Porsiyon (Tek)'),
        (11, 'Tavuk Şiş Servis', 'Izgara', 550::numeric, 330::integer, 'Tavuk Şiş Porsiyon (1,5)'),
        (12, 'Kanat Servis', 'Izgara', 460::numeric, 250::integer, 'Kanat Porsiyon (Tek)'),
        (13, 'Kanat Servis', 'Izgara', 580::numeric, 370::integer, 'Kanat Porsiyon (1,5)'),
        (14, 'Kıyma Dürüm', 'Izgara', 250::numeric, 90::integer, ''),
        (15, 'Kuşbaşı Dürüm', 'Izgara', 280::numeric, 90::integer, ''),
        (16, 'Kaburga Dürüm', 'Izgara', 280::numeric, 100::integer, ''),
        (17, 'Ciğer Dürüm', 'Izgara', 320::numeric, 100::integer, ''),
        (18, 'Tavuk Şiş Dürüm', 'Izgara', 220::numeric, 150::integer, ''),
        (19, 'Kola', 'İçecek', 90::numeric, NULL::integer, 'Kutu Kola'),
        (20, 'Fanta', 'İçecek', 90::numeric, NULL::integer, 'Kutu Fanta'),
        (21, 'Sprite', 'İçecek', 90::numeric, NULL::integer, 'Kutu Sprite'),
        (22, 'Kola', 'İçecek', 65::numeric, NULL::integer, 'Şişe Kola'),
        (23, 'Fanta', 'İçecek', 65::numeric, NULL::integer, 'Şişe Fanta'),
        (24, 'Sprite', 'İçecek', 65::numeric, NULL::integer, 'Şişe Sprite'),
        (25, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (26, 'Ayran', 'İçecek', 65::numeric, NULL::integer, 'Ayran'),
        (27, 'Su', 'İçecek', 40::numeric, NULL::integer, ''),
        (28, 'Şalgam', 'İçecek', 65::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Kıyma Porsiyon', 'Izgara', 580::numeric, 150::integer, 'Kıyma Porsiyon (Tek)'),
        (2, 'Kıyma Porsiyon', 'Izgara', 675::numeric, 225::integer, 'Kıyma Porsiyon (1,5)'),
        (3, 'Ciğer Servis', 'Izgara', 600::numeric, 200::integer, 'Ciğer Porsiyon (Tek)'),
        (4, 'Ciğer Servis', 'Izgara', 700::numeric, 300::integer, 'Ciğer Porsiyon (1,5)'),
        (5, 'Kuşbaşı Porsiyon', 'Izgara', 600::numeric, 190::integer, 'Kuşbaşı Porsiyon (Tek)'),
        (6, 'Kuşbaşı Porsiyon', 'Izgara', 700::numeric, 280::integer, 'Kuşbaşı Porsiyon (1,5)'),
        (7, 'Y. Kara Porsiyon', 'Izgara', 800::numeric, 230::integer, 'Y. Kara Porsiyon (Tek)'),
        (8, 'Kaburga Porsiyon', 'Izgara', 600::numeric, 180::integer, 'Kaburga Porsiyon (Tek)'),
        (9, 'Kaburga Porsiyon', 'Izgara', 700::numeric, 250::integer, 'Kaburga Porsiyon (1,5)'),
        (10, 'Tavuk Şiş Servis', 'Izgara', 450::numeric, 220::integer, 'Tavuk Şiş Porsiyon (Tek)'),
        (11, 'Tavuk Şiş Servis', 'Izgara', 550::numeric, 330::integer, 'Tavuk Şiş Porsiyon (1,5)'),
        (12, 'Kanat Servis', 'Izgara', 460::numeric, 250::integer, 'Kanat Porsiyon (Tek)'),
        (13, 'Kanat Servis', 'Izgara', 580::numeric, 370::integer, 'Kanat Porsiyon (1,5)'),
        (14, 'Kıyma Dürüm', 'Izgara', 250::numeric, 90::integer, ''),
        (15, 'Kuşbaşı Dürüm', 'Izgara', 280::numeric, 90::integer, ''),
        (16, 'Kaburga Dürüm', 'Izgara', 280::numeric, 100::integer, ''),
        (17, 'Ciğer Dürüm', 'Izgara', 320::numeric, 100::integer, ''),
        (18, 'Tavuk Şiş Dürüm', 'Izgara', 220::numeric, 150::integer, ''),
        (19, 'Kola', 'İçecek', 90::numeric, NULL::integer, 'Kutu Kola'),
        (20, 'Fanta', 'İçecek', 90::numeric, NULL::integer, 'Kutu Fanta'),
        (21, 'Sprite', 'İçecek', 90::numeric, NULL::integer, 'Kutu Sprite'),
        (22, 'Kola', 'İçecek', 65::numeric, NULL::integer, 'Şişe Kola'),
        (23, 'Fanta', 'İçecek', 65::numeric, NULL::integer, 'Şişe Fanta'),
        (24, 'Sprite', 'İçecek', 65::numeric, NULL::integer, 'Şişe Sprite'),
        (25, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (26, 'Ayran', 'İçecek', 65::numeric, NULL::integer, 'Ayran'),
        (27, 'Su', 'İçecek', 40::numeric, NULL::integer, ''),
        (28, 'Şalgam', 'İçecek', 65::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 25, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Kıyma Porsiyon', 'Izgara', 580::numeric, 150::integer, 'Kıyma Porsiyon (Tek)'),
        (2, 'Kıyma Porsiyon', 'Izgara', 675::numeric, 225::integer, 'Kıyma Porsiyon (1,5)'),
        (3, 'Ciğer Servis', 'Izgara', 600::numeric, 200::integer, 'Ciğer Porsiyon (Tek)'),
        (4, 'Ciğer Servis', 'Izgara', 700::numeric, 300::integer, 'Ciğer Porsiyon (1,5)'),
        (5, 'Kuşbaşı Porsiyon', 'Izgara', 600::numeric, 190::integer, 'Kuşbaşı Porsiyon (Tek)'),
        (6, 'Kuşbaşı Porsiyon', 'Izgara', 700::numeric, 280::integer, 'Kuşbaşı Porsiyon (1,5)'),
        (7, 'Y. Kara Porsiyon', 'Izgara', 800::numeric, 230::integer, 'Y. Kara Porsiyon (Tek)'),
        (8, 'Kaburga Porsiyon', 'Izgara', 600::numeric, 180::integer, 'Kaburga Porsiyon (Tek)'),
        (9, 'Kaburga Porsiyon', 'Izgara', 700::numeric, 250::integer, 'Kaburga Porsiyon (1,5)'),
        (10, 'Tavuk Şiş Servis', 'Izgara', 450::numeric, 220::integer, 'Tavuk Şiş Porsiyon (Tek)'),
        (11, 'Tavuk Şiş Servis', 'Izgara', 550::numeric, 330::integer, 'Tavuk Şiş Porsiyon (1,5)'),
        (12, 'Kanat Servis', 'Izgara', 460::numeric, 250::integer, 'Kanat Porsiyon (Tek)'),
        (13, 'Kanat Servis', 'Izgara', 580::numeric, 370::integer, 'Kanat Porsiyon (1,5)'),
        (14, 'Kıyma Dürüm', 'Izgara', 250::numeric, 90::integer, ''),
        (15, 'Kuşbaşı Dürüm', 'Izgara', 280::numeric, 90::integer, ''),
        (16, 'Kaburga Dürüm', 'Izgara', 280::numeric, 100::integer, ''),
        (17, 'Ciğer Dürüm', 'Izgara', 320::numeric, 100::integer, ''),
        (18, 'Tavuk Şiş Dürüm', 'Izgara', 220::numeric, 150::integer, ''),
        (19, 'Kola', 'İçecek', 90::numeric, NULL::integer, 'Kutu Kola'),
        (20, 'Fanta', 'İçecek', 90::numeric, NULL::integer, 'Kutu Fanta'),
        (21, 'Sprite', 'İçecek', 90::numeric, NULL::integer, 'Kutu Sprite'),
        (22, 'Kola', 'İçecek', 65::numeric, NULL::integer, 'Şişe Kola'),
        (23, 'Fanta', 'İçecek', 65::numeric, NULL::integer, 'Şişe Fanta'),
        (24, 'Sprite', 'İçecek', 65::numeric, NULL::integer, 'Şişe Sprite'),
        (25, 'Ayran', 'İçecek', 50::numeric, NULL::integer, 'Açık Ayran'),
        (26, 'Ayran', 'İçecek', 65::numeric, NULL::integer, 'Ayran'),
        (27, 'Su', 'İçecek', 40::numeric, NULL::integer, ''),
        (28, 'Şalgam', 'İçecek', 65::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 25;
    IF n <> 28 THEN
        RAISE EXCEPTION 'Beklenen 28 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Kıyma Kebap Restaurant: 28 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 25
ORDER BY m.id;
