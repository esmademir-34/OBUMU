-- =====================================================================
-- OBUMU - Katık Döner menüsü (restaurant_id = 3)
-- Hedef: YEREL PostgreSQL (obumu). Neon'da ÇALIŞTIRMAYIN.
-- Kaynak: QR menü https://menu.dotorganizereklam.com/katikdoner (menüde adı: Çoban Katık Döner) (13.12.2026)
-- Antakya/Bazuka/Zurna Dürüm -> mevcut Antakya/Bazuka/Zurna Döner ürünleriyle eşleştirildi (Açelya onayı)
-- 35 kalem. Gramaj menüde yok: weight_grams = NULL, weight_label = 'Gramaj belirtilmemiş'
-- Biftek: Dana; tavuk bölümündekiler: Tavuk; diğer "Et" ürünlerinde meat_type boş.
-- Tamamı tek transaction: herhangi bir hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

BEGIN;

-- 1) Güvenlik kontrolleri: doğru restoran mı, daha önce girilmiş mi?
DO $$
BEGIN
    IF (SELECT name FROM restaurants WHERE restaurant_id = 3) IS DISTINCT FROM 'Katık Döner' THEN
        RAISE EXCEPTION 'restaurant_id = 3 Katık Döner değil. İşlem durduruldu.';
    END IF;
    IF EXISTS (SELECT 1 FROM restaurant_products WHERE restaurant_id = 3) THEN
        RAISE EXCEPTION 'Katık Döner için zaten ürün var. Tekrar girilmedi.';
    END IF;
END $$;

-- 2) Sequence'ler mevcut en büyük ID'nin gerisinde kalmışsa ileri al (veri değiştirmez)
SELECT setval(pg_get_serial_sequence('products', 'product_id'),
              (SELECT MAX(product_id) FROM products));
SELECT setval(pg_get_serial_sequence('restaurant_products', 'restaurant_product_id'),
              (SELECT MAX(restaurant_product_id) FROM restaurant_products));

-- 3) Menü verisi (geçici tablo, COMMIT ile kendiliğinden silinir)
CREATE TEMP TABLE tmp_katik_menu (
    sira      integer,
    name      varchar(150),
    category  varchar(100),
    meat_type varchar(50),
    price     numeric
) ON COMMIT DROP;

INSERT INTO tmp_katik_menu (sira, name, category, meat_type, price) VALUES
(1, 'Antakya Döner + Ayran + Cips', 'Menü', 'Tavuk', 250),
(2, 'Zurna Dürüm + Ayran + Cips', 'Menü', 'Tavuk', 280),
(3, 'Biftek Tantuni (Lavaş)', 'Tantuni', 'Dana', 300),
(4, 'Biftek Tantuni (Somun)', 'Tantuni', 'Dana', 300),
(5, 'Yoğurtlu Biftek Tantuni', 'Tantuni', 'Dana', 320),
(6, 'Tavuk Tantuni (Lavaş)', 'Tantuni', 'Tavuk', 180),
(7, 'Tavuk Tantuni (Somun)', 'Tantuni', 'Tavuk', 180),
(8, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 'Tavuk', 220),
(9, 'Pilav Üstü Et Döner', 'Döner', NULL, 450),
(10, 'Et Döner Porsiyon', 'Döner', NULL, 450),
(11, 'Et İskender', 'Döner', NULL, 450),
(12, 'Et Sarma Beyti', 'Döner', NULL, 500),
(13, 'Et Döner Dürüm', 'Döner', NULL, 300),
(14, 'Zurna Et Dürüm', 'Döner', NULL, 350),
(15, 'Et Döner (Somun)', 'Döner', NULL, 300),
(16, 'Pilav Üstü Tavuk Döner', 'Döner', 'Tavuk', 380),
(17, 'Tavuk Döner Porsiyon', 'Döner', 'Tavuk', 380),
(18, 'Tavuk İskender', 'Döner', 'Tavuk', 380),
(19, 'Tavuk Sarma Beyti', 'Döner', 'Tavuk', 400),
(20, 'Yoğurtlu Tavuk Servis', 'Döner', 'Tavuk', 270),
(21, 'Antakya Döner', 'Döner', 'Tavuk', 200),
(22, 'Bazuka Döner', 'Döner', 'Tavuk', 220),
(23, 'Zurna Döner', 'Döner', 'Tavuk', 230),
(24, 'Piskopat Acılı Dürüm', 'Döner', 'Tavuk', 200),
(25, 'Kaşarlı Antakya Dürüm', 'Döner', 'Tavuk', 270),
(26, 'Erdemli Usulü Dürüm', 'Döner', 'Tavuk', 200),
(27, 'Tavuk Döner (Somun)', 'Döner', 'Tavuk', 200),
(28, 'Patates Kızartma', 'Yemek', NULL, 100),
(29, 'Coca-Cola', 'İçecek', NULL, 80),
(30, 'Fanta', 'İçecek', NULL, 80),
(31, 'Ayran', 'İçecek', NULL, 50),
(32, 'Şalgam', 'İçecek', NULL, 60),
(33, 'Su', 'İçecek', NULL, 20),
(34, 'Soda', 'İçecek', NULL, 50),
(35, 'Meyveli Soda', 'İçecek', NULL, 60);

-- 4) products: aynı isim + aynı kategoride ürün zaten varsa yenisi açılmaz
--    (ör. tantuniler, Et İskender, Antakya/Bazuka/Zurna Döner, Fanta, Şalgam, Su)
INSERT INTO products (name, category, meat_type)
SELECT t.name, t.category, t.meat_type
FROM tmp_katik_menu t
WHERE NOT EXISTS (
    SELECT 1 FROM products p
    WHERE p.name = t.name
      AND p.category IS NOT DISTINCT FROM t.category
)
ORDER BY t.sira;

-- 5) restaurant_products: Katık Döner fiyatları
INSERT INTO restaurant_products
    (restaurant_id, product_id, weight_grams, price, is_available, weight_label)
SELECT
    3,
    (SELECT MIN(p.product_id) FROM products p
      WHERE p.name = t.name
        AND p.category IS NOT DISTINCT FROM t.category),
    NULL,
    t.price,
    TRUE,
    'Gramaj belirtilmemiş'
FROM tmp_katik_menu t
ORDER BY t.sira;

-- 6) Kontrol: 35 kayıt girilmediyse her şey geri alınır
DO $$
DECLARE
    adet integer;
BEGIN
    SELECT COUNT(*) INTO adet FROM restaurant_products WHERE restaurant_id = 3;
    IF adet <> 35 THEN
        RAISE EXCEPTION 'Beklenen 35 kayıt, bulunan %. İşlem geri alınacak.', adet;
    END IF;
END $$;

COMMIT;

-- 7) Doğrulama (yalnızca okuma)
SELECT
    (SELECT COUNT(*) FROM restaurant_products WHERE restaurant_id = 3) AS katik_doner_kalem,
    (SELECT COUNT(*) FROM products)                                     AS toplam_urun,
    (SELECT COUNT(*) FROM restaurant_products)                          AS toplam_restoran_urun;
