-- =====================================================================
-- OBUMU - Fetih 1453 menüsü (restaurant_id = 6)
-- Hedef: YEREL PostgreSQL (obumu). Neon'da ÇALIŞTIRMAYIN.
-- Kaynak: 4 menü fotoğrafı; Gözleme 250, Oralet Kakao 40 Açelya'nın onayıyla (13.12.2026)
-- Yazım düzeltmeleri: Farppucino->Frappuccino, Cappucino->Cappuccino, Arabiatta->Arrabbiata, Sahlep->Salep; Kivi/Muz/Kakao -> Oralet ...
-- 64 kalem. Gramaj menüde yok: weight_grams = NULL, weight_label = 'Gramaj belirtilmemiş'
-- meat_type yalnızca adında "Tavuk" geçen ürünlere yazıldı.
-- Tamamı tek transaction: herhangi bir hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

BEGIN;

-- 1) Güvenlik kontrolleri: doğru restoran mı, daha önce girilmiş mi?
DO $$
BEGIN
    IF (SELECT name FROM restaurants WHERE restaurant_id = 6) IS DISTINCT FROM 'Fetih 1453' THEN
        RAISE EXCEPTION 'restaurant_id = 6 Fetih 1453 değil. İşlem durduruldu.';
    END IF;
    IF EXISTS (SELECT 1 FROM restaurant_products WHERE restaurant_id = 6) THEN
        RAISE EXCEPTION 'Fetih 1453 için zaten ürün var. Tekrar girilmedi.';
    END IF;
END $$;

-- 2) Sequence'ler mevcut en büyük ID'nin gerisinde kalmışsa ileri al (veri değiştirmez)
SELECT setval(pg_get_serial_sequence('products', 'product_id'),
              (SELECT MAX(product_id) FROM products));
SELECT setval(pg_get_serial_sequence('restaurant_products', 'restaurant_product_id'),
              (SELECT MAX(restaurant_product_id) FROM restaurant_products));

-- 3) Menü verisi (geçici tablo, COMMIT ile kendiliğinden silinir)
CREATE TEMP TABLE tmp_fetih_menu (
    sira      integer,
    name      varchar(150),
    category  varchar(100),
    meat_type varchar(50),
    price     numeric
) ON COMMIT DROP;

INSERT INTO tmp_fetih_menu (sira, name, category, meat_type, price) VALUES
(1, 'Serpme Kahvaltı (En Az İki Kişilik)', 'Kahvaltı', NULL, 1200),
(2, 'Kahvaltı Tabağı', 'Kahvaltı', NULL, 250),
(3, 'Simit Tabağı', 'Kahvaltı', NULL, 230),
(4, 'Tost', 'Kahvaltı', NULL, 230),
(5, 'Omlet', 'Kahvaltı', NULL, 200),
(6, 'Menemen', 'Kahvaltı', NULL, 200),
(7, 'Sahanda Yumurta', 'Kahvaltı', NULL, 150),
(8, 'Gözleme', 'Kahvaltı', NULL, 250),
(9, 'Mercimek Çorbası', 'Çorba', NULL, 150),
(10, 'Paça Çorbası', 'Çorba', NULL, 270),
(11, 'Tavuk Çorbası', 'Çorba', 'Tavuk', 200),
(12, 'Tavuklu Kremalı Penne', 'Yemek', 'Tavuk', 300),
(13, 'Kremalı Köri Soslu Alfredo', 'Yemek', NULL, 250),
(14, 'Arrabbiata Soslu Makarna', 'Yemek', NULL, 250),
(15, 'Pesto Soslu Penne', 'Yemek', NULL, 270),
(16, 'Köri Soslu Makarna', 'Yemek', NULL, 250),
(17, 'Tavuk Salata', 'Salata', 'Tavuk', 350),
(18, 'Waffle', 'Tatlı', NULL, 200),
(19, 'Adet Pasta', 'Tatlı', NULL, 220),
(20, 'Fırın Sütlaç', 'Tatlı', NULL, 100),
(21, 'Supangle', 'Tatlı', NULL, 100),
(22, 'Cedric Grolet Fındıklı', 'Tatlı', NULL, 250),
(23, 'Cedric Grolet Antep Fıstıklı', 'Tatlı', NULL, 250),
(24, 'Trileçe Karamelli', 'Tatlı', NULL, 150),
(25, 'Trileçe Frambuazlı', 'Tatlı', NULL, 150),
(26, 'Trileçe Çikolatalı', 'Tatlı', NULL, 150),
(27, 'Mozaik Pasta Dilim', 'Tatlı', NULL, 150),
(28, 'Ekler', 'Tatlı', NULL, 25),
(29, 'Special Fetih 1453 Fıstıklı', 'Tatlı', NULL, 170),
(30, 'Kuru Pasta Porsiyon', 'Tatlı', NULL, 80),
(31, 'Magnolia', 'Tatlı', NULL, 180),
(32, 'Tiramisu', 'Tatlı', NULL, 150),
(33, 'Su', 'İçecek', NULL, 20),
(34, 'Kutu Kola', 'İçecek', NULL, 80),
(35, 'Fuse Tea (Mango, Şeftali, Çilek, Karpuz)', 'İçecek', NULL, 80),
(36, 'Sade Soda', 'İçecek', NULL, 30),
(37, 'Meyveli Soda', 'İçecek', NULL, 40),
(38, 'Link', 'İçecek', NULL, 30),
(39, 'Gazoz', 'İçecek', NULL, 45),
(40, 'Küçük Meyve Suyu (Şeftali, Karpuz, Vişne, Orman Meyveli, Ananas, Kayısı, Karışık)', 'İçecek', NULL, 30),
(41, 'Çay', 'İçecek', NULL, 20),
(42, 'Oralet', 'İçecek', NULL, 35),
(43, 'Ihlamur', 'İçecek', NULL, 50),
(44, 'Sıcak Çikolata', 'İçecek', NULL, 50),
(45, 'Salep', 'İçecek', NULL, 50),
(46, 'Oralet Kivi', 'İçecek', NULL, 35),
(47, 'Oralet Muz', 'İçecek', NULL, 35),
(48, 'Oralet Kakao', 'İçecek', NULL, 40),
(49, 'Milkshake', 'İçecek', NULL, 180),
(50, 'Frozen', 'İçecek', NULL, 200),
(51, 'Karamelli Latte', 'Kahve', NULL, 180),
(52, 'Vanilyalı Latte', 'Kahve', NULL, 180),
(53, 'Klasik Ice Latte', 'Kahve', NULL, 150),
(54, 'Iced Mocha', 'Kahve', NULL, 180),
(55, 'Iced Karamel Macchiato', 'Kahve', NULL, 180),
(56, 'Iced Americano', 'Kahve', NULL, 150),
(57, 'Iced White Mocha', 'Kahve', NULL, 180),
(58, 'Frappuccino', 'Kahve', NULL, 150),
(59, 'Americano', 'Kahve', NULL, 150),
(60, 'Latte', 'Kahve', NULL, 150),
(61, 'Mocha', 'Kahve', NULL, 155),
(62, 'Cappuccino', 'Kahve', NULL, 150),
(63, 'Caramel Macchiato', 'Kahve', NULL, 180),
(64, 'White Mocha', 'Kahve', NULL, 150);

-- 4) products: aynı isim + aynı kategoride ürün zaten varsa yenisi açılmaz
--    (ör. Su, Kutu Kola, Çay, Salep, Sıcak Çikolata, Oralet çeşitleri, Magnolia, Americano, Latte, Cappuccino)
INSERT INTO products (name, category, meat_type)
SELECT t.name, t.category, t.meat_type
FROM tmp_fetih_menu t
WHERE NOT EXISTS (
    SELECT 1 FROM products p
    WHERE p.name = t.name
      AND p.category IS NOT DISTINCT FROM t.category
)
ORDER BY t.sira;

-- 5) restaurant_products: Fetih 1453 fiyatları
INSERT INTO restaurant_products
    (restaurant_id, product_id, weight_grams, price, is_available, weight_label)
SELECT
    6,
    (SELECT MIN(p.product_id) FROM products p
      WHERE p.name = t.name
        AND p.category IS NOT DISTINCT FROM t.category),
    NULL,
    t.price,
    TRUE,
    'Gramaj belirtilmemiş'
FROM tmp_fetih_menu t
ORDER BY t.sira;

-- 6) Kontrol: 64 kayıt girilmediyse her şey geri alınır
DO $$
DECLARE
    adet integer;
BEGIN
    SELECT COUNT(*) INTO adet FROM restaurant_products WHERE restaurant_id = 6;
    IF adet <> 64 THEN
        RAISE EXCEPTION 'Beklenen 64 kayıt, bulunan %. İşlem geri alınacak.', adet;
    END IF;
END $$;

COMMIT;

-- 7) Doğrulama (yalnızca okuma)
SELECT
    (SELECT COUNT(*) FROM restaurant_products WHERE restaurant_id = 6) AS fetih_1453_kalem,
    (SELECT COUNT(*) FROM products)                                     AS toplam_urun,
    (SELECT COUNT(*) FROM restaurant_products)                          AS toplam_restoran_urun;
