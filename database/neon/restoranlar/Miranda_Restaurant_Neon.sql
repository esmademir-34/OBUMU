-- =====================================================================
-- OBUMU - Miranda Restaurant menüsü (restaurant_id = 20) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 33 kalem. Kaynak: menü fotoğrafı (13.12.2026). 'Lavaş, Somun' tek fiyatlı ürünler iki ayrı kayıt olarak girildi. Gramaj yok -> grams NULL (ayran ml bilgisi adda).
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 20 AND name = 'Miranda Restaurant') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 20 Miranda Restaurant değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 20) THEN
        RAISE EXCEPTION 'Miranda Restaurant için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Erdemli Usulü Dürüm', 'Döner', 170::numeric, NULL::integer, 'Erdemli Usulü Döner'),
        (2, 'Antakya Döner', 'Döner', 170::numeric, NULL::integer, ''),
        (3, 'Bazuka Döner', 'Döner', 200::numeric, NULL::integer, 'Bazuka'),
        (4, 'Zurna Döner', 'Döner', 220::numeric, NULL::integer, 'Zurna'),
        (5, 'Pilav Üstü Döner', 'Döner', 240::numeric, NULL::integer, 'Pilav Üstü'),
        (6, 'Tavuk İskender', 'Döner', 260::numeric, NULL::integer, ''),
        (7, 'Tavuk Tantuni (Lavaş)', 'Tantuni', 170::numeric, NULL::integer, 'Lavaş Tavuk Tantuni'),
        (8, 'Tavuk Tantuni (Somun)', 'Tantuni', 170::numeric, NULL::integer, 'Somun Tavuk Tantuni'),
        (9, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (10, 'Tavuk Tantuni Servis', 'Tantuni', 240::numeric, NULL::integer, 'Servis Tavuk Tantuni'),
        (11, 'Et Tantuni (Lavaş)', 'Tantuni', 250::numeric, NULL::integer, 'Lavaş Et Tantuni'),
        (12, 'Et Tantuni (Somun)', 'Tantuni', 250::numeric, NULL::integer, 'Somun Et Tantuni'),
        (13, 'Yoğurtlu Et Tantuni', 'Tantuni', 280::numeric, NULL::integer, ''),
        (14, 'Et Tantuni Servis', 'Tantuni', 300::numeric, NULL::integer, 'Servis Et Tantuni'),
        (15, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (16, 'Patates Kızartma', 'Yemek', 100::numeric, NULL::integer, '1 Porsiyon Patates Kızartması'),
        (17, 'Patso', 'Yemek', 130::numeric, NULL::integer, 'Patso Sade'),
        (18, 'Karışık Patso', 'Yemek', 150::numeric, NULL::integer, 'Patso Karışık'),
        (19, 'Antakya Döner + Ayran', 'Menü', 170::numeric, NULL::integer, 'Öğrenci Menü: Antakya Döner + Ayran'),
        (20, 'Tavuk Tantuni + Ayran', 'Menü', 170::numeric, NULL::integer, 'Tavuk Tantuni Menü: Tavuk Tantuni + Ayran'),
        (21, 'Et Tantuni + Ayran', 'Menü', 280::numeric, NULL::integer, 'Et Tantuni Menü: Et Tantuni + Ayran'),
        (22, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (23, 'Ayran Küçük', 'İçecek', 40::numeric, NULL::integer, 'K. Ayran 170 ml'),
        (24, 'Ayran Büyük', 'İçecek', 60::numeric, NULL::integer, 'B. Ayran 270 ml'),
        (25, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, ''),
        (26, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Şişe Kola'),
        (27, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (28, 'Ankara Gazozu', 'İçecek', 80::numeric, NULL::integer, 'Ankara Gazoz'),
        (29, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Kutu Fanta - Yedigün'),
        (30, 'Fuse Tea', 'İçecek', 80::numeric, NULL::integer, ''),
        (31, 'Sade Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (32, 'Meyveli Soda', 'İçecek', 50::numeric, NULL::integer, ''),
        (33, '1 L Pepsi', 'İçecek', 130::numeric, NULL::integer, '1 Lt Pepsi')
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
        (1, 'Erdemli Usulü Dürüm', 'Döner', 170::numeric, NULL::integer, 'Erdemli Usulü Döner'),
        (2, 'Antakya Döner', 'Döner', 170::numeric, NULL::integer, ''),
        (3, 'Bazuka Döner', 'Döner', 200::numeric, NULL::integer, 'Bazuka'),
        (4, 'Zurna Döner', 'Döner', 220::numeric, NULL::integer, 'Zurna'),
        (5, 'Pilav Üstü Döner', 'Döner', 240::numeric, NULL::integer, 'Pilav Üstü'),
        (6, 'Tavuk İskender', 'Döner', 260::numeric, NULL::integer, ''),
        (7, 'Tavuk Tantuni (Lavaş)', 'Tantuni', 170::numeric, NULL::integer, 'Lavaş Tavuk Tantuni'),
        (8, 'Tavuk Tantuni (Somun)', 'Tantuni', 170::numeric, NULL::integer, 'Somun Tavuk Tantuni'),
        (9, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (10, 'Tavuk Tantuni Servis', 'Tantuni', 240::numeric, NULL::integer, 'Servis Tavuk Tantuni'),
        (11, 'Et Tantuni (Lavaş)', 'Tantuni', 250::numeric, NULL::integer, 'Lavaş Et Tantuni'),
        (12, 'Et Tantuni (Somun)', 'Tantuni', 250::numeric, NULL::integer, 'Somun Et Tantuni'),
        (13, 'Yoğurtlu Et Tantuni', 'Tantuni', 280::numeric, NULL::integer, ''),
        (14, 'Et Tantuni Servis', 'Tantuni', 300::numeric, NULL::integer, 'Servis Et Tantuni'),
        (15, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (16, 'Patates Kızartma', 'Yemek', 100::numeric, NULL::integer, '1 Porsiyon Patates Kızartması'),
        (17, 'Patso', 'Yemek', 130::numeric, NULL::integer, 'Patso Sade'),
        (18, 'Karışık Patso', 'Yemek', 150::numeric, NULL::integer, 'Patso Karışık'),
        (19, 'Antakya Döner + Ayran', 'Menü', 170::numeric, NULL::integer, 'Öğrenci Menü: Antakya Döner + Ayran'),
        (20, 'Tavuk Tantuni + Ayran', 'Menü', 170::numeric, NULL::integer, 'Tavuk Tantuni Menü: Tavuk Tantuni + Ayran'),
        (21, 'Et Tantuni + Ayran', 'Menü', 280::numeric, NULL::integer, 'Et Tantuni Menü: Et Tantuni + Ayran'),
        (22, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (23, 'Ayran Küçük', 'İçecek', 40::numeric, NULL::integer, 'K. Ayran 170 ml'),
        (24, 'Ayran Büyük', 'İçecek', 60::numeric, NULL::integer, 'B. Ayran 270 ml'),
        (25, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, ''),
        (26, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Şişe Kola'),
        (27, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (28, 'Ankara Gazozu', 'İçecek', 80::numeric, NULL::integer, 'Ankara Gazoz'),
        (29, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Kutu Fanta - Yedigün'),
        (30, 'Fuse Tea', 'İçecek', 80::numeric, NULL::integer, ''),
        (31, 'Sade Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (32, 'Meyveli Soda', 'İçecek', 50::numeric, NULL::integer, ''),
        (33, '1 L Pepsi', 'İçecek', 130::numeric, NULL::integer, '1 Lt Pepsi')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Erdemli Usulü Dürüm', 'Döner', 170::numeric, NULL::integer, 'Erdemli Usulü Döner'),
        (2, 'Antakya Döner', 'Döner', 170::numeric, NULL::integer, ''),
        (3, 'Bazuka Döner', 'Döner', 200::numeric, NULL::integer, 'Bazuka'),
        (4, 'Zurna Döner', 'Döner', 220::numeric, NULL::integer, 'Zurna'),
        (5, 'Pilav Üstü Döner', 'Döner', 240::numeric, NULL::integer, 'Pilav Üstü'),
        (6, 'Tavuk İskender', 'Döner', 260::numeric, NULL::integer, ''),
        (7, 'Tavuk Tantuni (Lavaş)', 'Tantuni', 170::numeric, NULL::integer, 'Lavaş Tavuk Tantuni'),
        (8, 'Tavuk Tantuni (Somun)', 'Tantuni', 170::numeric, NULL::integer, 'Somun Tavuk Tantuni'),
        (9, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (10, 'Tavuk Tantuni Servis', 'Tantuni', 240::numeric, NULL::integer, 'Servis Tavuk Tantuni'),
        (11, 'Et Tantuni (Lavaş)', 'Tantuni', 250::numeric, NULL::integer, 'Lavaş Et Tantuni'),
        (12, 'Et Tantuni (Somun)', 'Tantuni', 250::numeric, NULL::integer, 'Somun Et Tantuni'),
        (13, 'Yoğurtlu Et Tantuni', 'Tantuni', 280::numeric, NULL::integer, ''),
        (14, 'Et Tantuni Servis', 'Tantuni', 300::numeric, NULL::integer, 'Servis Et Tantuni'),
        (15, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (16, 'Patates Kızartma', 'Yemek', 100::numeric, NULL::integer, '1 Porsiyon Patates Kızartması'),
        (17, 'Patso', 'Yemek', 130::numeric, NULL::integer, 'Patso Sade'),
        (18, 'Karışık Patso', 'Yemek', 150::numeric, NULL::integer, 'Patso Karışık'),
        (19, 'Antakya Döner + Ayran', 'Menü', 170::numeric, NULL::integer, 'Öğrenci Menü: Antakya Döner + Ayran'),
        (20, 'Tavuk Tantuni + Ayran', 'Menü', 170::numeric, NULL::integer, 'Tavuk Tantuni Menü: Tavuk Tantuni + Ayran'),
        (21, 'Et Tantuni + Ayran', 'Menü', 280::numeric, NULL::integer, 'Et Tantuni Menü: Et Tantuni + Ayran'),
        (22, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (23, 'Ayran Küçük', 'İçecek', 40::numeric, NULL::integer, 'K. Ayran 170 ml'),
        (24, 'Ayran Büyük', 'İçecek', 60::numeric, NULL::integer, 'B. Ayran 270 ml'),
        (25, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, ''),
        (26, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Şişe Kola'),
        (27, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (28, 'Ankara Gazozu', 'İçecek', 80::numeric, NULL::integer, 'Ankara Gazoz'),
        (29, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Kutu Fanta - Yedigün'),
        (30, 'Fuse Tea', 'İçecek', 80::numeric, NULL::integer, ''),
        (31, 'Sade Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (32, 'Meyveli Soda', 'İçecek', 50::numeric, NULL::integer, ''),
        (33, '1 L Pepsi', 'İçecek', 130::numeric, NULL::integer, '1 Lt Pepsi')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 20, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Erdemli Usulü Dürüm', 'Döner', 170::numeric, NULL::integer, 'Erdemli Usulü Döner'),
        (2, 'Antakya Döner', 'Döner', 170::numeric, NULL::integer, ''),
        (3, 'Bazuka Döner', 'Döner', 200::numeric, NULL::integer, 'Bazuka'),
        (4, 'Zurna Döner', 'Döner', 220::numeric, NULL::integer, 'Zurna'),
        (5, 'Pilav Üstü Döner', 'Döner', 240::numeric, NULL::integer, 'Pilav Üstü'),
        (6, 'Tavuk İskender', 'Döner', 260::numeric, NULL::integer, ''),
        (7, 'Tavuk Tantuni (Lavaş)', 'Tantuni', 170::numeric, NULL::integer, 'Lavaş Tavuk Tantuni'),
        (8, 'Tavuk Tantuni (Somun)', 'Tantuni', 170::numeric, NULL::integer, 'Somun Tavuk Tantuni'),
        (9, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 200::numeric, NULL::integer, ''),
        (10, 'Tavuk Tantuni Servis', 'Tantuni', 240::numeric, NULL::integer, 'Servis Tavuk Tantuni'),
        (11, 'Et Tantuni (Lavaş)', 'Tantuni', 250::numeric, NULL::integer, 'Lavaş Et Tantuni'),
        (12, 'Et Tantuni (Somun)', 'Tantuni', 250::numeric, NULL::integer, 'Somun Et Tantuni'),
        (13, 'Yoğurtlu Et Tantuni', 'Tantuni', 280::numeric, NULL::integer, ''),
        (14, 'Et Tantuni Servis', 'Tantuni', 300::numeric, NULL::integer, 'Servis Et Tantuni'),
        (15, 'Mercimek Çorbası', 'Çorba', 150::numeric, NULL::integer, ''),
        (16, 'Patates Kızartma', 'Yemek', 100::numeric, NULL::integer, '1 Porsiyon Patates Kızartması'),
        (17, 'Patso', 'Yemek', 130::numeric, NULL::integer, 'Patso Sade'),
        (18, 'Karışık Patso', 'Yemek', 150::numeric, NULL::integer, 'Patso Karışık'),
        (19, 'Antakya Döner + Ayran', 'Menü', 170::numeric, NULL::integer, 'Öğrenci Menü: Antakya Döner + Ayran'),
        (20, 'Tavuk Tantuni + Ayran', 'Menü', 170::numeric, NULL::integer, 'Tavuk Tantuni Menü: Tavuk Tantuni + Ayran'),
        (21, 'Et Tantuni + Ayran', 'Menü', 280::numeric, NULL::integer, 'Et Tantuni Menü: Et Tantuni + Ayran'),
        (22, 'Su', 'İçecek', 20::numeric, NULL::integer, ''),
        (23, 'Ayran Küçük', 'İçecek', 40::numeric, NULL::integer, 'K. Ayran 170 ml'),
        (24, 'Ayran Büyük', 'İçecek', 60::numeric, NULL::integer, 'B. Ayran 270 ml'),
        (25, 'Şalgam', 'İçecek', 60::numeric, NULL::integer, ''),
        (26, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Şişe Kola'),
        (27, 'Kola', 'İçecek', 80::numeric, NULL::integer, 'Kutu Kola'),
        (28, 'Ankara Gazozu', 'İçecek', 80::numeric, NULL::integer, 'Ankara Gazoz'),
        (29, 'Fanta', 'İçecek', 80::numeric, NULL::integer, 'Kutu Fanta - Yedigün'),
        (30, 'Fuse Tea', 'İçecek', 80::numeric, NULL::integer, ''),
        (31, 'Sade Soda', 'İçecek', 30::numeric, NULL::integer, ''),
        (32, 'Meyveli Soda', 'İçecek', 50::numeric, NULL::integer, ''),
        (33, '1 L Pepsi', 'İçecek', 130::numeric, NULL::integer, '1 Lt Pepsi')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 20;
    IF n <> 33 THEN
        RAISE EXCEPTION 'Beklenen 33 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Miranda Restaurant: 33 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 20
ORDER BY m.id;
