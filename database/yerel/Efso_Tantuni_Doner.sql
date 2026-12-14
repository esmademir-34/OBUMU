-- =====================================================================
-- OBUMU - Efso Tantuni Döner menüsü (restaurant_id = 7)
-- Hedef: YEREL PostgreSQL (obumu). Neon'da ÇALIŞTIRMAYIN.
-- Kaynak: menü fotoğrafı + Açelya'nın yazdığı fiyatlar (13.12.2026)
-- 17 kalem. Gramaj menüde yok: weight_grams = NULL, weight_label = 'Gramaj belirtilmemiş'
-- Biftek tantuniler: meat_type = Dana (Açelya onayı). Diğer "Et" ürünlerinde meat_type boş.
-- Tamamı tek transaction: herhangi bir hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

BEGIN;

-- 1) Güvenlik kontrolleri: doğru restoran mı, daha önce girilmiş mi?
DO $$
BEGIN
    IF (SELECT name FROM restaurants WHERE restaurant_id = 7) IS DISTINCT FROM 'Efso Tantuni Döner' THEN
        RAISE EXCEPTION 'restaurant_id = 7 Efso Tantuni Döner değil. İşlem durduruldu.';
    END IF;
    IF EXISTS (SELECT 1 FROM restaurant_products WHERE restaurant_id = 7) THEN
        RAISE EXCEPTION 'Efso Tantuni Döner için zaten ürün var. Tekrar girilmedi.';
    END IF;
END $$;

-- 2) Sequence'ler mevcut en büyük ID'nin gerisinde kalmışsa ileri al (veri değiştirmez)
SELECT setval(pg_get_serial_sequence('products', 'product_id'),
              (SELECT MAX(product_id) FROM products));
SELECT setval(pg_get_serial_sequence('restaurant_products', 'restaurant_product_id'),
              (SELECT MAX(restaurant_product_id) FROM restaurant_products));

-- 3) Menü verisi (geçici tablo, COMMIT ile kendiliğinden silinir)
CREATE TEMP TABLE tmp_efso_menu (
    sira      integer,
    name      varchar(150),
    category  varchar(100),
    meat_type varchar(50),
    price     numeric
) ON COMMIT DROP;

INSERT INTO tmp_efso_menu (sira, name, category, meat_type, price) VALUES
(1, 'Biftek Tantuni (Lavaş)', 'Tantuni', 'Dana', 300),
(2, 'Biftek Tantuni (Somun)', 'Tantuni', 'Dana', 300),
(3, 'Tavuk Tantuni (Somun)', 'Tantuni', 'Tavuk', 180),
(4, 'Tavuk Tantuni (Lavaş)', 'Tantuni', 'Tavuk', 180),
(5, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 'Tavuk', 220),
(6, 'Yoğurtlu Et Tantuni', 'Tantuni', NULL, 350),
(7, 'Pilav Üstü Tavuk Döner', 'Döner', 'Tavuk', 280),
(8, 'Pilav Üstü Et Tantuni', 'Tantuni', NULL, 600),
(9, 'Tavuk Döner (Somun)', 'Döner', 'Tavuk', 180),
(10, 'Tavuk Döner (Pide/Lavaş)', 'Döner', 'Tavuk', 180),
(11, 'Ayran (Sütaş Cam Şişe)', 'İçecek', NULL, 50),
(12, 'Pepsi/Yedigün Şişe', 'İçecek', NULL, 70),
(13, 'Pepsi/Yedigün Kutu', 'İçecek', NULL, 80),
(14, 'Şalgam Suyu', 'İçecek', NULL, 60),
(15, 'Ankara Gazozu', 'İçecek', NULL, 60),
(16, 'Maden Suyu', 'İçecek', NULL, 50),
(17, 'Şişe Su', 'İçecek', NULL, 20);

-- 4) products: aynı isim + aynı kategoride ürün zaten varsa yenisi açılmaz
--    (ör. tavuk tantuniler, yoğurtlu tantuniler, pilav üstüler, Tavuk Döner (Somun), Ankara Gazozu)
INSERT INTO products (name, category, meat_type)
SELECT t.name, t.category, t.meat_type
FROM tmp_efso_menu t
WHERE NOT EXISTS (
    SELECT 1 FROM products p
    WHERE p.name = t.name
      AND p.category IS NOT DISTINCT FROM t.category
)
ORDER BY t.sira;

-- 5) restaurant_products: Efso Tantuni Döner fiyatları
INSERT INTO restaurant_products
    (restaurant_id, product_id, weight_grams, price, is_available, weight_label)
SELECT
    7,
    (SELECT MIN(p.product_id) FROM products p
      WHERE p.name = t.name
        AND p.category IS NOT DISTINCT FROM t.category),
    NULL,
    t.price,
    TRUE,
    'Gramaj belirtilmemiş'
FROM tmp_efso_menu t
ORDER BY t.sira;

-- 6) Kontrol: 17 kayıt girilmediyse her şey geri alınır
DO $$
DECLARE
    adet integer;
BEGIN
    SELECT COUNT(*) INTO adet FROM restaurant_products WHERE restaurant_id = 7;
    IF adet <> 17 THEN
        RAISE EXCEPTION 'Beklenen 17 kayıt, bulunan %. İşlem geri alınacak.', adet;
    END IF;
END $$;

COMMIT;

-- 7) Doğrulama (yalnızca okuma)
SELECT
    (SELECT COUNT(*) FROM restaurant_products WHERE restaurant_id = 7) AS efso_kalem,
    (SELECT COUNT(*) FROM products)                                     AS toplam_urun,
    (SELECT COUNT(*) FROM restaurant_products)                          AS toplam_restoran_urun;
