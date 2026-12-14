-- =====================================================================
-- OBUMU - Kırmızı Tantuni menüsü (restaurant_id = 1)
-- Hedef: YEREL PostgreSQL (obumu). Neon'da ÇALIŞTIRMAYIN.
-- Kaynak: menü fotoğrafı (13.12.2026). Şişe Kola fiyatsız (—) olduğu için dahil edilmedi.
-- 17 kalem. Gramaj menüde yok: weight_grams = NULL, weight_label = 'Gramaj belirtilmemiş'
-- Biftek: Dana; tavuk ürünleri ve Servis Döner: Tavuk (Açelya onayı).
-- Tamamı tek transaction: herhangi bir hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

BEGIN;

-- 1) Güvenlik kontrolleri: doğru restoran mı, daha önce girilmiş mi?
DO $$
BEGIN
    IF (SELECT name FROM restaurants WHERE restaurant_id = 1) IS DISTINCT FROM 'Kırmızı Tantuni' THEN
        RAISE EXCEPTION 'restaurant_id = 1 Kırmızı Tantuni değil. İşlem durduruldu.';
    END IF;
    IF EXISTS (SELECT 1 FROM restaurant_products WHERE restaurant_id = 1) THEN
        RAISE EXCEPTION 'Kırmızı Tantuni için zaten ürün var. Tekrar girilmedi.';
    END IF;
END $$;

-- 2) Sequence'ler mevcut en büyük ID'nin gerisinde kalmışsa ileri al (veri değiştirmez)
SELECT setval(pg_get_serial_sequence('products', 'product_id'),
              (SELECT MAX(product_id) FROM products));
SELECT setval(pg_get_serial_sequence('restaurant_products', 'restaurant_product_id'),
              (SELECT MAX(restaurant_product_id) FROM restaurant_products));

-- 3) Menü verisi (geçici tablo, COMMIT ile kendiliğinden silinir)
CREATE TEMP TABLE tmp_kirmizi_menu (
    sira      integer,
    name      varchar(150),
    category  varchar(100),
    meat_type varchar(50),
    price     numeric
) ON COMMIT DROP;

INSERT INTO tmp_kirmizi_menu (sira, name, category, meat_type, price) VALUES
(1, 'Biftek Tantuni (Somun)', 'Tantuni', 'Dana', 300),
(2, 'Biftek Tantuni (Lavaş)', 'Tantuni', 'Dana', 300),
(3, 'Biftek Tantuni (Açık)', 'Tantuni', 'Dana', 300),
(4, 'Yoğurtlu Biftek Tantuni', 'Tantuni', 'Dana', 320),
(5, 'Biftek Tantuni Porsiyon', 'Tantuni', 'Dana', 500),
(6, 'Tavuk Tantuni (Somun)', 'Tantuni', 'Tavuk', 180),
(7, 'Tavuk Tantuni (Lavaş)', 'Tantuni', 'Tavuk', 180),
(8, 'Tavuk Tantuni (Açık)', 'Tantuni', 'Tavuk', 180),
(9, 'Yoğurtlu Tavuk Tantuni', 'Tantuni', 'Tavuk', 200),
(10, 'Tavuk Döner', 'Döner', 'Tavuk', 180),
(11, 'Antakya Döner', 'Döner', 'Tavuk', 180),
(12, 'Servis Döner', 'Döner', 'Tavuk', 250),
(13, 'Kutu Kola', 'İçecek', NULL, 80),
(14, 'Şalgam', 'İçecek', NULL, 50),
(15, 'Ayran', 'İçecek', NULL, 50),
(16, 'Soda', 'İçecek', NULL, 50),
(17, 'Su', 'İçecek', NULL, 20);

-- 4) products: aynı isim + aynı kategoride ürün zaten varsa yenisi açılmaz
--    (ör. biftek/tavuk tantuniler, Tavuk Döner, Antakya Döner, içecekler)
INSERT INTO products (name, category, meat_type)
SELECT t.name, t.category, t.meat_type
FROM tmp_kirmizi_menu t
WHERE NOT EXISTS (
    SELECT 1 FROM products p
    WHERE p.name = t.name
      AND p.category IS NOT DISTINCT FROM t.category
)
ORDER BY t.sira;

-- 5) restaurant_products: Kırmızı Tantuni fiyatları
INSERT INTO restaurant_products
    (restaurant_id, product_id, weight_grams, price, is_available, weight_label)
SELECT
    1,
    (SELECT MIN(p.product_id) FROM products p
      WHERE p.name = t.name
        AND p.category IS NOT DISTINCT FROM t.category),
    NULL,
    t.price,
    TRUE,
    'Gramaj belirtilmemiş'
FROM tmp_kirmizi_menu t
ORDER BY t.sira;

-- 6) Kontrol: 17 kayıt girilmediyse her şey geri alınır
DO $$
DECLARE
    adet integer;
BEGIN
    SELECT COUNT(*) INTO adet FROM restaurant_products WHERE restaurant_id = 1;
    IF adet <> 17 THEN
        RAISE EXCEPTION 'Beklenen 17 kayıt, bulunan %. İşlem geri alınacak.', adet;
    END IF;
END $$;

COMMIT;

-- 7) Doğrulama (yalnızca okuma)
SELECT
    (SELECT COUNT(*) FROM restaurant_products WHERE restaurant_id = 1) AS kirmizi_tantuni_kalem,
    (SELECT COUNT(*) FROM products)                                     AS toplam_urun,
    (SELECT COUNT(*) FROM restaurant_products)                          AS toplam_restoran_urun;
