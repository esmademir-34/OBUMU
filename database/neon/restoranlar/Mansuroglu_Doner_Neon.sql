-- =====================================================================
-- OBUMU - Mansuroğlu Döner Erdemli Şube menüsü (restaurant_id = 15) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 22 kalem. Kaynak: menü fotoğrafı + Açelya'nın ilettiği fiyatlar (14.12.2026). Gramajlar menüde yazılı (tavuk döner miktarı).
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 15 AND name = 'Mansuroğlu Döner Erdemli Şube') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 15 Mansuroğlu Döner Erdemli Şube değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 15) THEN
        RAISE EXCEPTION 'Mansuroğlu Döner Erdemli Şube için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Antakya Döner', 'Döner', 200::numeric, 80::integer, 'Mansuroğlu Antakya Döner Dürüm'),
        (2, 'Zurna Döner', 'Döner', 230::numeric, 100::integer, 'Mansuroğlu Zurna Antakya Döner Dürüm'),
        (3, 'Vejetaryen Dürüm', 'Döner', 160::numeric, NULL::integer, 'Vejeteryan Dürüm'),
        (4, 'Zurna Vejetaryen Dürüm', 'Döner', 170::numeric, NULL::integer, 'Zurna Vejeteryan Dürüm'),
        (5, 'Antakya Döner', 'Döner', 270::numeric, 120::integer, 'Double: Mansuroğlu Antakya Döner Dürüm'),
        (6, 'Zurna Döner', 'Döner', 280::numeric, 140::integer, 'Double: Mansuroğlu Zurna Antakya Döner Dürüm'),
        (7, 'Antakya Döner', 'Döner', 320::numeric, 140::integer, 'Mansuroğlu Double Antakya Döner Dürüm'),
        (8, 'Zurna Döner', 'Döner', 350::numeric, 180::integer, 'Mansuroğlu Double Zurna Tavuk Döner Dürüm'),
        (9, 'Tavuk Döner Porsiyon', 'Döner', 300::numeric, 110::integer, 'Mansuroğlu Antakya (1 Porsiyon)'),
        (10, 'Tavuk Döner Porsiyon', 'Döner', 350::numeric, 160::integer, 'Mansuroğlu Antakya (1,5 Porsiyon)'),
        (11, 'Pilav Üstü Tavuk Döner', 'Döner', 300::numeric, 120::integer, 'Pilav Üstü Tavuk Döner (1 Porsiyon)'),
        (12, 'Pilav Üstü Tavuk Döner', 'Döner', 350::numeric, 170::integer, 'Pilav Üstü Tavuk Döner (1,5 Porsiyon)'),
        (13, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola (330 ml)'),
        (14, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Şişe Cola (330 ml)'),
        (15, 'Coca-Cola Zero', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola Zero (330 ml)'),
        (16, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Fanta (330 ml)'),
        (17, 'Sprite', 'İçecek', 80::numeric, NULL::integer, 'Sprite (330 ml)'),
        (18, 'Fuse Tea', 'İçecek', 80::numeric, NULL::integer, 'Fuse Tea (330 ml)'),
        (19, 'Soda', 'İçecek', 50::numeric, NULL::integer, 'Soda (200 ml)'),
        (20, 'Ayran', 'İçecek', 55::numeric, NULL::integer, 'Ayran (300 ml)'),
        (21, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, 'Şalgam (250 ml)'),
        (22, 'Su', 'İçecek', 20::numeric, NULL::integer, 'Su (500 ml)')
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
        (1, 'Antakya Döner', 'Döner', 200::numeric, 80::integer, 'Mansuroğlu Antakya Döner Dürüm'),
        (2, 'Zurna Döner', 'Döner', 230::numeric, 100::integer, 'Mansuroğlu Zurna Antakya Döner Dürüm'),
        (3, 'Vejetaryen Dürüm', 'Döner', 160::numeric, NULL::integer, 'Vejeteryan Dürüm'),
        (4, 'Zurna Vejetaryen Dürüm', 'Döner', 170::numeric, NULL::integer, 'Zurna Vejeteryan Dürüm'),
        (5, 'Antakya Döner', 'Döner', 270::numeric, 120::integer, 'Double: Mansuroğlu Antakya Döner Dürüm'),
        (6, 'Zurna Döner', 'Döner', 280::numeric, 140::integer, 'Double: Mansuroğlu Zurna Antakya Döner Dürüm'),
        (7, 'Antakya Döner', 'Döner', 320::numeric, 140::integer, 'Mansuroğlu Double Antakya Döner Dürüm'),
        (8, 'Zurna Döner', 'Döner', 350::numeric, 180::integer, 'Mansuroğlu Double Zurna Tavuk Döner Dürüm'),
        (9, 'Tavuk Döner Porsiyon', 'Döner', 300::numeric, 110::integer, 'Mansuroğlu Antakya (1 Porsiyon)'),
        (10, 'Tavuk Döner Porsiyon', 'Döner', 350::numeric, 160::integer, 'Mansuroğlu Antakya (1,5 Porsiyon)'),
        (11, 'Pilav Üstü Tavuk Döner', 'Döner', 300::numeric, 120::integer, 'Pilav Üstü Tavuk Döner (1 Porsiyon)'),
        (12, 'Pilav Üstü Tavuk Döner', 'Döner', 350::numeric, 170::integer, 'Pilav Üstü Tavuk Döner (1,5 Porsiyon)'),
        (13, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola (330 ml)'),
        (14, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Şişe Cola (330 ml)'),
        (15, 'Coca-Cola Zero', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola Zero (330 ml)'),
        (16, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Fanta (330 ml)'),
        (17, 'Sprite', 'İçecek', 80::numeric, NULL::integer, 'Sprite (330 ml)'),
        (18, 'Fuse Tea', 'İçecek', 80::numeric, NULL::integer, 'Fuse Tea (330 ml)'),
        (19, 'Soda', 'İçecek', 50::numeric, NULL::integer, 'Soda (200 ml)'),
        (20, 'Ayran', 'İçecek', 55::numeric, NULL::integer, 'Ayran (300 ml)'),
        (21, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, 'Şalgam (250 ml)'),
        (22, 'Su', 'İçecek', 20::numeric, NULL::integer, 'Su (500 ml)')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Antakya Döner', 'Döner', 200::numeric, 80::integer, 'Mansuroğlu Antakya Döner Dürüm'),
        (2, 'Zurna Döner', 'Döner', 230::numeric, 100::integer, 'Mansuroğlu Zurna Antakya Döner Dürüm'),
        (3, 'Vejetaryen Dürüm', 'Döner', 160::numeric, NULL::integer, 'Vejeteryan Dürüm'),
        (4, 'Zurna Vejetaryen Dürüm', 'Döner', 170::numeric, NULL::integer, 'Zurna Vejeteryan Dürüm'),
        (5, 'Antakya Döner', 'Döner', 270::numeric, 120::integer, 'Double: Mansuroğlu Antakya Döner Dürüm'),
        (6, 'Zurna Döner', 'Döner', 280::numeric, 140::integer, 'Double: Mansuroğlu Zurna Antakya Döner Dürüm'),
        (7, 'Antakya Döner', 'Döner', 320::numeric, 140::integer, 'Mansuroğlu Double Antakya Döner Dürüm'),
        (8, 'Zurna Döner', 'Döner', 350::numeric, 180::integer, 'Mansuroğlu Double Zurna Tavuk Döner Dürüm'),
        (9, 'Tavuk Döner Porsiyon', 'Döner', 300::numeric, 110::integer, 'Mansuroğlu Antakya (1 Porsiyon)'),
        (10, 'Tavuk Döner Porsiyon', 'Döner', 350::numeric, 160::integer, 'Mansuroğlu Antakya (1,5 Porsiyon)'),
        (11, 'Pilav Üstü Tavuk Döner', 'Döner', 300::numeric, 120::integer, 'Pilav Üstü Tavuk Döner (1 Porsiyon)'),
        (12, 'Pilav Üstü Tavuk Döner', 'Döner', 350::numeric, 170::integer, 'Pilav Üstü Tavuk Döner (1,5 Porsiyon)'),
        (13, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola (330 ml)'),
        (14, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Şişe Cola (330 ml)'),
        (15, 'Coca-Cola Zero', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola Zero (330 ml)'),
        (16, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Fanta (330 ml)'),
        (17, 'Sprite', 'İçecek', 80::numeric, NULL::integer, 'Sprite (330 ml)'),
        (18, 'Fuse Tea', 'İçecek', 80::numeric, NULL::integer, 'Fuse Tea (330 ml)'),
        (19, 'Soda', 'İçecek', 50::numeric, NULL::integer, 'Soda (200 ml)'),
        (20, 'Ayran', 'İçecek', 55::numeric, NULL::integer, 'Ayran (300 ml)'),
        (21, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, 'Şalgam (250 ml)'),
        (22, 'Su', 'İçecek', 20::numeric, NULL::integer, 'Su (500 ml)')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 15, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Antakya Döner', 'Döner', 200::numeric, 80::integer, 'Mansuroğlu Antakya Döner Dürüm'),
        (2, 'Zurna Döner', 'Döner', 230::numeric, 100::integer, 'Mansuroğlu Zurna Antakya Döner Dürüm'),
        (3, 'Vejetaryen Dürüm', 'Döner', 160::numeric, NULL::integer, 'Vejeteryan Dürüm'),
        (4, 'Zurna Vejetaryen Dürüm', 'Döner', 170::numeric, NULL::integer, 'Zurna Vejeteryan Dürüm'),
        (5, 'Antakya Döner', 'Döner', 270::numeric, 120::integer, 'Double: Mansuroğlu Antakya Döner Dürüm'),
        (6, 'Zurna Döner', 'Döner', 280::numeric, 140::integer, 'Double: Mansuroğlu Zurna Antakya Döner Dürüm'),
        (7, 'Antakya Döner', 'Döner', 320::numeric, 140::integer, 'Mansuroğlu Double Antakya Döner Dürüm'),
        (8, 'Zurna Döner', 'Döner', 350::numeric, 180::integer, 'Mansuroğlu Double Zurna Tavuk Döner Dürüm'),
        (9, 'Tavuk Döner Porsiyon', 'Döner', 300::numeric, 110::integer, 'Mansuroğlu Antakya (1 Porsiyon)'),
        (10, 'Tavuk Döner Porsiyon', 'Döner', 350::numeric, 160::integer, 'Mansuroğlu Antakya (1,5 Porsiyon)'),
        (11, 'Pilav Üstü Tavuk Döner', 'Döner', 300::numeric, 120::integer, 'Pilav Üstü Tavuk Döner (1 Porsiyon)'),
        (12, 'Pilav Üstü Tavuk Döner', 'Döner', 350::numeric, 170::integer, 'Pilav Üstü Tavuk Döner (1,5 Porsiyon)'),
        (13, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola (330 ml)'),
        (14, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Şişe Cola (330 ml)'),
        (15, 'Coca-Cola Zero', 'İçecek', 80::numeric, NULL::integer, 'Coca Cola Zero (330 ml)'),
        (16, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Fanta (330 ml)'),
        (17, 'Sprite', 'İçecek', 80::numeric, NULL::integer, 'Sprite (330 ml)'),
        (18, 'Fuse Tea', 'İçecek', 80::numeric, NULL::integer, 'Fuse Tea (330 ml)'),
        (19, 'Soda', 'İçecek', 50::numeric, NULL::integer, 'Soda (200 ml)'),
        (20, 'Ayran', 'İçecek', 55::numeric, NULL::integer, 'Ayran (300 ml)'),
        (21, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, 'Şalgam (250 ml)'),
        (22, 'Su', 'İçecek', 20::numeric, NULL::integer, 'Su (500 ml)')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 15;
    IF n <> 22 THEN
        RAISE EXCEPTION 'Beklenen 22 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Mansuroğlu Döner Erdemli Şube: 22 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 15
ORDER BY m.id;
