-- =====================================================================
-- OBUMU - Köşem Restoran menüsü (restaurant_id = 30) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 21 kalem. Kaynak: menü afişi + Açelya'nın ilettiği mesajlar (13.12.2026). Gramaj yok -> grams NULL. menuitem.name = menüdeki tam ad (varsa).
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 30 AND name = 'Köşem Restoran') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 30 Köşem Restoran değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 30) THEN
        RAISE EXCEPTION 'Köşem Restoran için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Sulu Yemek + Pilav + Salata', 'Menü', 230::numeric, NULL::integer, ''),
        (2, 'Büyük Lahmacun Menü', 'Menü', 250::numeric, NULL::integer, '1,5 Büyük Porsiyon Lahmacun + Yeşillik + Salata'),
        (3, 'Tavuk Şiş Dürüm', 'Izgara', 200::numeric, NULL::integer, 'Tavuk Şiş Dürüm + Salata'),
        (4, 'Adana Kebap Dürüm', 'Izgara', 250::numeric, NULL::integer, 'Adana Kebap Dürüm + Salata'),
        (5, 'Adana Kebap Servis', 'Izgara', 450::numeric, NULL::integer, 'Adana Kebap Servis + Salata + Bir Parça Lahmacun İkram'),
        (6, 'Tavuk Şiş Servis', 'Izgara', 450::numeric, NULL::integer, 'Tavuk Şiş Servis + Salata + Bir Parça Lahmacun İkram'),
        (7, 'Et Kavurma', 'Yemek', 400::numeric, NULL::integer, ''),
        (8, 'Kilis Tava', 'Yemek', 280::numeric, NULL::integer, ''),
        (9, 'Tas Kebabı', 'Yemek', 280::numeric, NULL::integer, ''),
        (10, 'Sade Pilav', 'Yemek', 100::numeric, NULL::integer, ''),
        (11, 'Sade Sulu Yemek', 'Yemek', 200::numeric, NULL::integer, 'Sade Sulu Yemek (et yemeği hariç)'),
        (12, 'Lahmacun', 'Lahmacun', 70::numeric, NULL::integer, 'Lahmacun (adet)'),
        (13, 'Mercimek Çorbası', 'Çorba', 130::numeric, NULL::integer, 'Tereyağlı Mercimek Çorbası'),
        (14, 'Paça Çorbası', 'Çorba', 270::numeric, NULL::integer, ''),
        (15, 'Fırın Sütlaç', 'Tatlı', 120::numeric, NULL::integer, ''),
        (16, 'Cacık', 'Meze', 70::numeric, NULL::integer, 'Cacık Yoğurt'),
        (17, 'Su', 'İçecek', 20::numeric, NULL::integer, 'Küçük Su'),
        (18, 'Kutu Kola', 'İçecek', 70::numeric, NULL::integer, ''),
        (19, 'Şişe Kola', 'İçecek', 50::numeric, NULL::integer, ''),
        (20, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (21, 'Ayran', 'İçecek', 40::numeric, NULL::integer, '')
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
        (1, 'Sulu Yemek + Pilav + Salata', 'Menü', 230::numeric, NULL::integer, ''),
        (2, 'Büyük Lahmacun Menü', 'Menü', 250::numeric, NULL::integer, '1,5 Büyük Porsiyon Lahmacun + Yeşillik + Salata'),
        (3, 'Tavuk Şiş Dürüm', 'Izgara', 200::numeric, NULL::integer, 'Tavuk Şiş Dürüm + Salata'),
        (4, 'Adana Kebap Dürüm', 'Izgara', 250::numeric, NULL::integer, 'Adana Kebap Dürüm + Salata'),
        (5, 'Adana Kebap Servis', 'Izgara', 450::numeric, NULL::integer, 'Adana Kebap Servis + Salata + Bir Parça Lahmacun İkram'),
        (6, 'Tavuk Şiş Servis', 'Izgara', 450::numeric, NULL::integer, 'Tavuk Şiş Servis + Salata + Bir Parça Lahmacun İkram'),
        (7, 'Et Kavurma', 'Yemek', 400::numeric, NULL::integer, ''),
        (8, 'Kilis Tava', 'Yemek', 280::numeric, NULL::integer, ''),
        (9, 'Tas Kebabı', 'Yemek', 280::numeric, NULL::integer, ''),
        (10, 'Sade Pilav', 'Yemek', 100::numeric, NULL::integer, ''),
        (11, 'Sade Sulu Yemek', 'Yemek', 200::numeric, NULL::integer, 'Sade Sulu Yemek (et yemeği hariç)'),
        (12, 'Lahmacun', 'Lahmacun', 70::numeric, NULL::integer, 'Lahmacun (adet)'),
        (13, 'Mercimek Çorbası', 'Çorba', 130::numeric, NULL::integer, 'Tereyağlı Mercimek Çorbası'),
        (14, 'Paça Çorbası', 'Çorba', 270::numeric, NULL::integer, ''),
        (15, 'Fırın Sütlaç', 'Tatlı', 120::numeric, NULL::integer, ''),
        (16, 'Cacık', 'Meze', 70::numeric, NULL::integer, 'Cacık Yoğurt'),
        (17, 'Su', 'İçecek', 20::numeric, NULL::integer, 'Küçük Su'),
        (18, 'Kutu Kola', 'İçecek', 70::numeric, NULL::integer, ''),
        (19, 'Şişe Kola', 'İçecek', 50::numeric, NULL::integer, ''),
        (20, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (21, 'Ayran', 'İçecek', 40::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Sulu Yemek + Pilav + Salata', 'Menü', 230::numeric, NULL::integer, ''),
        (2, 'Büyük Lahmacun Menü', 'Menü', 250::numeric, NULL::integer, '1,5 Büyük Porsiyon Lahmacun + Yeşillik + Salata'),
        (3, 'Tavuk Şiş Dürüm', 'Izgara', 200::numeric, NULL::integer, 'Tavuk Şiş Dürüm + Salata'),
        (4, 'Adana Kebap Dürüm', 'Izgara', 250::numeric, NULL::integer, 'Adana Kebap Dürüm + Salata'),
        (5, 'Adana Kebap Servis', 'Izgara', 450::numeric, NULL::integer, 'Adana Kebap Servis + Salata + Bir Parça Lahmacun İkram'),
        (6, 'Tavuk Şiş Servis', 'Izgara', 450::numeric, NULL::integer, 'Tavuk Şiş Servis + Salata + Bir Parça Lahmacun İkram'),
        (7, 'Et Kavurma', 'Yemek', 400::numeric, NULL::integer, ''),
        (8, 'Kilis Tava', 'Yemek', 280::numeric, NULL::integer, ''),
        (9, 'Tas Kebabı', 'Yemek', 280::numeric, NULL::integer, ''),
        (10, 'Sade Pilav', 'Yemek', 100::numeric, NULL::integer, ''),
        (11, 'Sade Sulu Yemek', 'Yemek', 200::numeric, NULL::integer, 'Sade Sulu Yemek (et yemeği hariç)'),
        (12, 'Lahmacun', 'Lahmacun', 70::numeric, NULL::integer, 'Lahmacun (adet)'),
        (13, 'Mercimek Çorbası', 'Çorba', 130::numeric, NULL::integer, 'Tereyağlı Mercimek Çorbası'),
        (14, 'Paça Çorbası', 'Çorba', 270::numeric, NULL::integer, ''),
        (15, 'Fırın Sütlaç', 'Tatlı', 120::numeric, NULL::integer, ''),
        (16, 'Cacık', 'Meze', 70::numeric, NULL::integer, 'Cacık Yoğurt'),
        (17, 'Su', 'İçecek', 20::numeric, NULL::integer, 'Küçük Su'),
        (18, 'Kutu Kola', 'İçecek', 70::numeric, NULL::integer, ''),
        (19, 'Şişe Kola', 'İçecek', 50::numeric, NULL::integer, ''),
        (20, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (21, 'Ayran', 'İçecek', 40::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 30, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Sulu Yemek + Pilav + Salata', 'Menü', 230::numeric, NULL::integer, ''),
        (2, 'Büyük Lahmacun Menü', 'Menü', 250::numeric, NULL::integer, '1,5 Büyük Porsiyon Lahmacun + Yeşillik + Salata'),
        (3, 'Tavuk Şiş Dürüm', 'Izgara', 200::numeric, NULL::integer, 'Tavuk Şiş Dürüm + Salata'),
        (4, 'Adana Kebap Dürüm', 'Izgara', 250::numeric, NULL::integer, 'Adana Kebap Dürüm + Salata'),
        (5, 'Adana Kebap Servis', 'Izgara', 450::numeric, NULL::integer, 'Adana Kebap Servis + Salata + Bir Parça Lahmacun İkram'),
        (6, 'Tavuk Şiş Servis', 'Izgara', 450::numeric, NULL::integer, 'Tavuk Şiş Servis + Salata + Bir Parça Lahmacun İkram'),
        (7, 'Et Kavurma', 'Yemek', 400::numeric, NULL::integer, ''),
        (8, 'Kilis Tava', 'Yemek', 280::numeric, NULL::integer, ''),
        (9, 'Tas Kebabı', 'Yemek', 280::numeric, NULL::integer, ''),
        (10, 'Sade Pilav', 'Yemek', 100::numeric, NULL::integer, ''),
        (11, 'Sade Sulu Yemek', 'Yemek', 200::numeric, NULL::integer, 'Sade Sulu Yemek (et yemeği hariç)'),
        (12, 'Lahmacun', 'Lahmacun', 70::numeric, NULL::integer, 'Lahmacun (adet)'),
        (13, 'Mercimek Çorbası', 'Çorba', 130::numeric, NULL::integer, 'Tereyağlı Mercimek Çorbası'),
        (14, 'Paça Çorbası', 'Çorba', 270::numeric, NULL::integer, ''),
        (15, 'Fırın Sütlaç', 'Tatlı', 120::numeric, NULL::integer, ''),
        (16, 'Cacık', 'Meze', 70::numeric, NULL::integer, 'Cacık Yoğurt'),
        (17, 'Su', 'İçecek', 20::numeric, NULL::integer, 'Küçük Su'),
        (18, 'Kutu Kola', 'İçecek', 70::numeric, NULL::integer, ''),
        (19, 'Şişe Kola', 'İçecek', 50::numeric, NULL::integer, ''),
        (20, 'Şalgam', 'İçecek', 50::numeric, NULL::integer, ''),
        (21, 'Ayran', 'İçecek', 40::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 30;
    IF n <> 21 THEN
        RAISE EXCEPTION 'Beklenen 21 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Köşem Restoran: 21 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 30
ORDER BY m.id;
