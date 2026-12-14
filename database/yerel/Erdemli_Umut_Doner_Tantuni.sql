-- =====================================================================
-- OBUMU - Erdemli Umut Döner Tantuni menüsü (restaurant_id = 23)
-- Hedef: YEREL PostgreSQL (obumu). Neon'da ÇALIŞTIRMAYIN.
-- Kaynak: menü fotoğrafı + Açelya'nın eklediği 4 et döner ürünü (13.12.2026)
-- 36 kalem. Gramaj menüde yok: weight_grams = NULL, weight_label = 'Gramaj belirtilmemiş'
-- "Et" ürünlerinde ve köftede et türü menüde yazmadığı için meat_type boş bırakıldı.
-- Tamamı tek transaction: herhangi bir hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

BEGIN;

-- 1) Güvenlik kontrolleri: doğru restoran mı, daha önce girilmiş mi?
DO $$
BEGIN
    IF (SELECT name FROM restaurants WHERE restaurant_id = 23) IS DISTINCT FROM 'Erdemli Umut Döner Tantuni' THEN
        RAISE EXCEPTION 'restaurant_id = 23 Erdemli Umut Döner Tantuni değil. İşlem durduruldu.';
    END IF;
    IF EXISTS (SELECT 1 FROM restaurant_products WHERE restaurant_id = 23) THEN
        RAISE EXCEPTION 'Erdemli Umut Döner Tantuni için zaten ürün var. Tekrar girilmedi.';
    END IF;
END $$;

-- 2) Sequence'ler mevcut en büyük ID'nin gerisinde kalmışsa ileri al (veri değiştirmez)
SELECT setval(pg_get_serial_sequence('products', 'product_id'),
              (SELECT MAX(product_id) FROM products));
SELECT setval(pg_get_serial_sequence('restaurant_products', 'restaurant_product_id'),
              (SELECT MAX(restaurant_product_id) FROM restaurant_products));

-- 3) Menü verisi (geçici tablo, COMMIT ile kendiliğinden silinir)
CREATE TEMP TABLE tmp_umut_menu (
    sira      integer,
    name      varchar(150),
    category  varchar(100),
    meat_type varchar(50),
    price     numeric
) ON COMMIT DROP;

INSERT INTO tmp_umut_menu (sira, name, category, meat_type, price) VALUES
-- Tavuk Döner (6)
(1,  'Tavuk Döner (Pide)',         'Döner',   'Tavuk', 170),
(2,  'Tavuk Döner (Çift Pide)',    'Döner',   'Tavuk', 190),
(3,  'Tavuk Döner (Somun)',        'Döner',   'Tavuk', 170),
(4,  'Tavuk Döner (Lavaş)',        'Döner',   'Tavuk', 170),
(5,  'Pilav Üstü Tavuk Döner',     'Döner',   'Tavuk', 270),
(6,  'Tavuk İskender',             'Döner',   'Tavuk', 270),
-- Et Döner (4) - fotoğraf dışında Açelya'nın verdiği bilgi
(7,  'Et Döner Dürüm',             'Döner',   NULL,    270),
(8,  'Et Döner (Somun)',           'Döner',   NULL,    270),
(9,  'Pilav Üstü Et Döner',        'Döner',   NULL,    400),
(10, 'Et İskender',                'Döner',   NULL,    450),
-- Tavuk Tantuni (6)
(11, 'Tavuk Tantuni (Pide)',       'Tantuni', 'Tavuk', 170),
(12, 'Tavuk Tantuni (Çift Pide)',  'Tantuni', 'Tavuk', 190),
(13, 'Tavuk Tantuni (Lavaş)',      'Tantuni', 'Tavuk', 170),
(14, 'Tavuk Tantuni (Somun)',      'Tantuni', 'Tavuk', 170),
(15, 'Yoğurtlu Tavuk Tantuni',     'Tantuni', 'Tavuk', 200),
(16, 'Pilav Üstü Tavuk Tantuni',   'Tantuni', 'Tavuk', 270),
-- Et Tantuni (6)
(17, 'Et Tantuni (Lavaş)',         'Tantuni', NULL,    270),
(18, 'Et Tantuni (Pide)',          'Tantuni', NULL,    270),
(19, 'Et Tantuni (Çift Pide)',     'Tantuni', NULL,    280),
(20, 'Et Tantuni (Somun)',         'Tantuni', NULL,    270),
(21, 'Yoğurtlu Et Tantuni',        'Tantuni', NULL,    300),
(22, 'Pilav Üstü Et Tantuni',      'Tantuni', NULL,    550),
-- Köfte (2)
(23, 'Köfte',                      'Köfte',   NULL,    200),
(24, 'Pilav Üstü Köfte',           'Köfte',   NULL,    300),
-- Özel Dönerler (3)
(25, 'Antakya Döner',              'Döner',   NULL,    180),
(26, 'Bazuka Döner',               'Döner',   NULL,    200),
(27, 'Zurna Döner',                'Döner',   NULL,    210),
-- İçecekler (9)
(28, 'Ayran 200 ml',               'İçecek',  NULL,    30),
(29, 'Ayran 300 ml',               'İçecek',  NULL,    60),
(30, 'Kutu Kola',                  'İçecek',  NULL,    75),
(31, 'Şişe Kola',                  'İçecek',  NULL,    60),
(32, 'Su',                         'İçecek',  NULL,    15),
(33, '1 L Kola',                   'İçecek',  NULL,    120),
(34, '2,5 L Kola',                 'İçecek',  NULL,    150),
(35, 'Şalgam (Ali Göde)',          'İçecek',  NULL,    60),
(36, 'Şalgam Bardak (Mersin)',     'İçecek',  NULL,    50);

-- 4) products: aynı isim + aynı kategoride ürün zaten varsa yenisi açılmaz
--    (ör. Hatipoğlu'daki Antakya/Bazuka/Zurna Döner, Yoğurtlu Tavuk Tantuni,
--     Et Döner Dürüm ve Su tekrar kullanılır; böylece fiyatlar karşılaştırılabilir)
INSERT INTO products (name, category, meat_type)
SELECT t.name, t.category, t.meat_type
FROM tmp_umut_menu t
WHERE NOT EXISTS (
    SELECT 1 FROM products p
    WHERE p.name = t.name
      AND p.category IS NOT DISTINCT FROM t.category
)
ORDER BY t.sira;

-- 5) restaurant_products: Erdemli Umut Döner Tantuni fiyatları
INSERT INTO restaurant_products
    (restaurant_id, product_id, weight_grams, price, is_available, weight_label)
SELECT
    23,
    (SELECT MIN(p.product_id) FROM products p
      WHERE p.name = t.name
        AND p.category IS NOT DISTINCT FROM t.category),
    NULL,
    t.price,
    TRUE,
    'Gramaj belirtilmemiş'
FROM tmp_umut_menu t
ORDER BY t.sira;

-- 6) Kontrol: 36 kayıt girilmediyse her şey geri alınır
DO $$
DECLARE
    adet integer;
BEGIN
    SELECT COUNT(*) INTO adet FROM restaurant_products WHERE restaurant_id = 23;
    IF adet <> 36 THEN
        RAISE EXCEPTION 'Beklenen 36 kayıt, bulunan %. İşlem geri alınacak.', adet;
    END IF;
END $$;

COMMIT;

-- 7) Doğrulama (yalnızca okuma)
SELECT
    (SELECT COUNT(*) FROM restaurant_products WHERE restaurant_id = 23) AS umut_doner_kalem,
    (SELECT COUNT(*) FROM products)                                     AS toplam_urun,
    (SELECT COUNT(*) FROM restaurant_products)                          AS toplam_restoran_urun;
