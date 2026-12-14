-- =====================================================================
-- OBUMU - Koçaş Tantuni menüsü (restaurant_id = 35)
-- Hedef: YEREL PostgreSQL (obumu). Neon'da ÇALIŞTIRMAYIN.
-- Kaynak: menü fotoğrafı; ayran fiyatları Açelya'dan (küçük 30, büyük 40) (13.12.2026)
-- Ad netleştirmeleri: Yoğurtlu Tavuk/Et -> ... Tantuni, Et Somon -> Et Tantuni (Somun), Et Açık -> Et Tantuni (Açık)
-- 12 kalem. Gramaj menüde yok: weight_grams = NULL, weight_label = 'Gramaj belirtilmemiş'
-- Et ürünlerinde et türü belirtilmediği için meat_type boş bırakıldı.
-- Tamamı tek transaction: herhangi bir hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

BEGIN;

-- 1) Güvenlik kontrolleri: doğru restoran mı, daha önce girilmiş mi?
DO $$
BEGIN
    IF (SELECT name FROM restaurants WHERE restaurant_id = 35) IS DISTINCT FROM 'Koçaş Tantuni' THEN
        RAISE EXCEPTION 'restaurant_id = 35 Koçaş Tantuni değil. İşlem durduruldu.';
    END IF;
    IF EXISTS (SELECT 1 FROM restaurant_products WHERE restaurant_id = 35) THEN
        RAISE EXCEPTION 'Koçaş Tantuni için zaten ürün var. Tekrar girilmedi.';
    END IF;
END $$;

-- 2) Sequence'ler mevcut en büyük ID'nin gerisinde kalmışsa ileri al (veri değiştirmez)
SELECT setval(pg_get_serial_sequence('products', 'product_id'),
              (SELECT MAX(product_id) FROM products));
SELECT setval(pg_get_serial_sequence('restaurant_products', 'restaurant_product_id'),
              (SELECT MAX(restaurant_product_id) FROM restaurant_products));

-- 3) Menü verisi (geçici tablo, COMMIT ile kendiliğinden silinir)
CREATE TEMP TABLE tmp_kocas_menu (
    sira      integer,
    name      varchar(150),
    category  varchar(100),
    meat_type varchar(50),
    price     numeric
) ON COMMIT DROP;

INSERT INTO tmp_kocas_menu (sira, name, category, meat_type, price) VALUES
(1,  'Et Tantuni',               'Tantuni', NULL,    270),
(2,  'Tavuk Tantuni',            'Tantuni', 'Tavuk', 150),
(3,  'Yoğurtlu Tavuk Tantuni',   'Tantuni', 'Tavuk', 180),
(4,  'Yoğurtlu Et Tantuni',      'Tantuni', NULL,    300),
(5,  'Et Tantuni (Somun)',       'Tantuni', NULL,    270),
(6,  'Et Tantuni (Açık)',        'Tantuni', NULL,    270),
(7,  'Ayran Küçük',              'İçecek',  NULL,    30),
(8,  'Ayran Büyük',              'İçecek',  NULL,    40),
(9,  'Kola',                     'İçecek',  NULL,    50),
(10, 'Şalgam',                   'İçecek',  NULL,    30),
(11, 'Fanta',                    'İçecek',  NULL,    50),
(12, 'Kutu Kola',                'İçecek',  NULL,    70);

-- 4) products: aynı isim + aynı kategoride ürün zaten varsa yenisi açılmaz
--    (ör. Et/Tavuk Tantuni, Yoğurtlu Tantuniler, Et Tantuni (Somun), Ayranlar, Kutu Kola)
INSERT INTO products (name, category, meat_type)
SELECT t.name, t.category, t.meat_type
FROM tmp_kocas_menu t
WHERE NOT EXISTS (
    SELECT 1 FROM products p
    WHERE p.name = t.name
      AND p.category IS NOT DISTINCT FROM t.category
)
ORDER BY t.sira;

-- 5) restaurant_products: Koçaş Tantuni fiyatları
INSERT INTO restaurant_products
    (restaurant_id, product_id, weight_grams, price, is_available, weight_label)
SELECT
    35,
    (SELECT MIN(p.product_id) FROM products p
      WHERE p.name = t.name
        AND p.category IS NOT DISTINCT FROM t.category),
    NULL,
    t.price,
    TRUE,
    'Gramaj belirtilmemiş'
FROM tmp_kocas_menu t
ORDER BY t.sira;

-- 6) Kontrol: 12 kayıt girilmediyse her şey geri alınır
DO $$
DECLARE
    adet integer;
BEGIN
    SELECT COUNT(*) INTO adet FROM restaurant_products WHERE restaurant_id = 35;
    IF adet <> 12 THEN
        RAISE EXCEPTION 'Beklenen 12 kayıt, bulunan %. İşlem geri alınacak.', adet;
    END IF;
END $$;

COMMIT;

-- 7) Doğrulama (yalnızca okuma)
SELECT
    (SELECT COUNT(*) FROM restaurant_products WHERE restaurant_id = 35) AS kocas_tantuni_kalem,
    (SELECT COUNT(*) FROM products)                                     AS toplam_urun,
    (SELECT COUNT(*) FROM restaurant_products)                          AS toplam_restoran_urun;
