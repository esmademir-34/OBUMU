-- =====================================================================
-- OBUMU - Devran Döner menüsü (restaurant_id = 26)
-- Hedef: YEREL PostgreSQL (obumu). Neon'da ÇALIŞTIRMAYIN.
-- Kaynak: Açelya'nın yazılı olarak ilettiği menü (13.12.2026)
-- 12 kalem. Gramaj menüde yok: weight_grams = NULL, weight_label = 'Gramaj belirtilmemiş'
-- Et tantunilerde ve "Pilav Üstü Döner"de (tavuk/et belirtilmedi) meat_type boş bırakıldı.
-- Tamamı tek transaction: herhangi bir hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

BEGIN;

-- 1) Güvenlik kontrolleri: doğru restoran mı, daha önce girilmiş mi?
DO $$
BEGIN
    IF (SELECT name FROM restaurants WHERE restaurant_id = 26) IS DISTINCT FROM 'Devran Döner' THEN
        RAISE EXCEPTION 'restaurant_id = 26 Devran Döner değil. İşlem durduruldu.';
    END IF;
    IF EXISTS (SELECT 1 FROM restaurant_products WHERE restaurant_id = 26) THEN
        RAISE EXCEPTION 'Devran Döner için zaten ürün var. Tekrar girilmedi.';
    END IF;
END $$;

-- 2) Sequence'ler mevcut en büyük ID'nin gerisinde kalmışsa ileri al (veri değiştirmez)
SELECT setval(pg_get_serial_sequence('products', 'product_id'),
              (SELECT MAX(product_id) FROM products));
SELECT setval(pg_get_serial_sequence('restaurant_products', 'restaurant_product_id'),
              (SELECT MAX(restaurant_product_id) FROM restaurant_products));

-- 3) Menü verisi (geçici tablo, COMMIT ile kendiliğinden silinir)
CREATE TEMP TABLE tmp_devran_menu (
    sira      integer,
    name      varchar(150),
    category  varchar(100),
    meat_type varchar(50),
    price     numeric
) ON COMMIT DROP;

INSERT INTO tmp_devran_menu (sira, name, category, meat_type, price) VALUES
(1,  'Tavuk Döner',              'Döner',   'Tavuk', 150),
(2,  'Pilav Üstü Döner',         'Döner',   NULL,    250),
(3,  'Tavuk Tantuni',            'Tantuni', 'Tavuk', 150),
(4,  'Yoğurtlu Tavuk Tantuni',   'Tantuni', 'Tavuk', 200),
(5,  'Et Tantuni',               'Tantuni', NULL,    270),
(6,  'Yoğurtlu Et Tantuni',      'Tantuni', NULL,    300),
(7,  'Acılı Şalgam',             'İçecek',  NULL,    50),
(8,  'Acısız Şalgam',            'İçecek',  NULL,    50),
(9,  'Ayran Büyük',              'İçecek',  NULL,    50),
(10, 'Ayran Küçük',              'İçecek',  NULL,    30),
(11, 'Kutu Kola',                'İçecek',  NULL,    80),
(12, 'Su',                       'İçecek',  NULL,    20);

-- 4) products: aynı isim + aynı kategoride ürün zaten varsa yenisi açılmaz
--    (ör. Tavuk Döner, Tavuk/Et Tantuni, Ayran Büyük/Küçük, Kutu Kola, Su mevcut ürünlere bağlanır)
INSERT INTO products (name, category, meat_type)
SELECT t.name, t.category, t.meat_type
FROM tmp_devran_menu t
WHERE NOT EXISTS (
    SELECT 1 FROM products p
    WHERE p.name = t.name
      AND p.category IS NOT DISTINCT FROM t.category
)
ORDER BY t.sira;

-- 5) restaurant_products: Devran Döner fiyatları
INSERT INTO restaurant_products
    (restaurant_id, product_id, weight_grams, price, is_available, weight_label)
SELECT
    26,
    (SELECT MIN(p.product_id) FROM products p
      WHERE p.name = t.name
        AND p.category IS NOT DISTINCT FROM t.category),
    NULL,
    t.price,
    TRUE,
    'Gramaj belirtilmemiş'
FROM tmp_devran_menu t
ORDER BY t.sira;

-- 6) Kontrol: 12 kayıt girilmediyse her şey geri alınır
DO $$
DECLARE
    adet integer;
BEGIN
    SELECT COUNT(*) INTO adet FROM restaurant_products WHERE restaurant_id = 26;
    IF adet <> 12 THEN
        RAISE EXCEPTION 'Beklenen 12 kayıt, bulunan %. İşlem geri alınacak.', adet;
    END IF;
END $$;

COMMIT;

-- 7) Doğrulama (yalnızca okuma)
SELECT
    (SELECT COUNT(*) FROM restaurant_products WHERE restaurant_id = 26) AS devran_doner_kalem,
    (SELECT COUNT(*) FROM products)                                     AS toplam_urun,
    (SELECT COUNT(*) FROM restaurant_products)                          AS toplam_restoran_urun;
