-- =====================================================================
-- OBUMU - Sokak Cafe menüsü (restaurant_id = 9)
-- Hedef: YEREL PostgreSQL (obumu). Neon'da ÇALIŞTIRMAYIN.
-- Kaynak: https://qr.kuik.rest/sokak-cafe (13.12.2026'da okundu)
-- 127 kalem ("Otomatik Masa Açılış" dahil edilmedi)
-- Gramaj menüde yok: weight_grams = NULL, weight_label = 'Gramaj belirtilmemiş'
-- Tamamı tek transaction: herhangi bir hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

BEGIN;

-- 1) Güvenlik kontrolleri: doğru restoran mı, daha önce girilmiş mi?
DO $$
BEGIN
    IF (SELECT name FROM restaurants WHERE restaurant_id = 9) IS DISTINCT FROM 'Sokak Cafe' THEN
        RAISE EXCEPTION 'restaurant_id = 9 Sokak Cafe değil. İşlem durduruldu.';
    END IF;
    IF EXISTS (SELECT 1 FROM restaurant_products WHERE restaurant_id = 9) THEN
        RAISE EXCEPTION 'Sokak Cafe için zaten ürün var. Tekrar girilmedi.';
    END IF;
END $$;

-- 2) Sequence'ler mevcut en büyük ID'nin gerisinde kalmışsa ileri al (veri değiştirmez)
SELECT setval(pg_get_serial_sequence('products', 'product_id'),
              (SELECT MAX(product_id) FROM products));
SELECT setval(pg_get_serial_sequence('restaurant_products', 'restaurant_product_id'),
              (SELECT MAX(restaurant_product_id) FROM restaurant_products));

-- 3) Menü verisi (geçici tablo, COMMIT ile kendiliğinden silinir)
CREATE TEMP TABLE tmp_sokak_menu (
    sira      integer,
    name      varchar(150),
    category  varchar(100),
    meat_type varchar(50),
    price     numeric
) ON COMMIT DROP;

INSERT INTO tmp_sokak_menu (sira, name, category, meat_type, price) VALUES
-- Su, Çay, Soda (17)
(1,  'Çay',                        'İçecek', NULL, 30),
(2,  'Su',                         'İçecek', NULL, 30),
(3,  'Double Çay',                 'İçecek', NULL, 40),
(4,  'Beypazarı Sade Soda',        'İçecek', NULL, 60),
(5,  'Churchill',                  'İçecek', NULL, 100),
(6,  'Nescafe',                    'İçecek', NULL, 85),
(7,  'Oralet Portakal',            'İçecek', NULL, 60),
(8,  'Oralet Karadut',             'İçecek', NULL, 60),
(9,  'Oralet Çilek',               'İçecek', NULL, 60),
(10, 'Oralet Kivi',                'İçecek', NULL, 60),
(11, 'Oralet Muz',                 'İçecek', NULL, 60),
(12, 'Oralet Kakao',               'İçecek', NULL, 60),
(13, 'Oralet Kuşburnu',            'İçecek', NULL, 60),
(14, 'Ballı Süt',                  'İçecek', NULL, 120),
(15, 'Çilekli Süt',                'İçecek', NULL, 85),
(16, 'Kakaolu Süt',                'İçecek', NULL, 85),
(17, 'Muzlu Süt',                  'İçecek', NULL, 85),
-- Türk Kahvesi (7)
(18, 'Türk Kahvesi',               'Kahve', NULL, 120),
(19, 'Double Türk Kahvesi',        'Kahve', NULL, 150),
(20, 'Tarzı Hususi Türk Kahvesi',  'Kahve', NULL, 140),
(21, 'Sütlü Türk Kahvesi',         'Kahve', NULL, 150),
(22, 'Double Sütlü Türk Kahvesi',  'Kahve', NULL, 170),
(23, 'Dibek Kahvesi',              'Kahve', NULL, 140),
(24, 'Menengiç Kahvesi',           'Kahve', NULL, 140),
-- Espresso - Soğuk Kahveler (12)
(25, 'Ice Americano',                    'Kahve', NULL, 160),
(26, 'Ice Latte',                        'Kahve', NULL, 190),
(27, 'Ice Aromalı Latte',                'Kahve', NULL, 200),
(28, 'Ice Filtre',                       'Kahve', NULL, 150),
(29, 'Ice Sütlü Filtre',                 'Kahve', NULL, 160),
(30, 'Ice Mocha',                        'Kahve', NULL, 205),
(31, 'Ice White Mocha',                  'Kahve', NULL, 205),
(32, 'Ice Zebra Mocha',                  'Kahve', NULL, 210),
(33, 'Ice Berry White',                  'Kahve', NULL, 210),
(34, 'Ice Chocolate Frappuccino',        'Kahve', NULL, 210),
(35, 'Ice Caramel Frappuccino',          'Kahve', NULL, 210),
(36, 'Ice White Chocolate Frappuccino',  'Kahve', NULL, 210),
-- Espresso - Sıcak Kahveler (12)
(37, 'Filtre Kahve',               'Kahve', NULL, 140),
(38, 'Sütlü Filtre Kahve',         'Kahve', NULL, 150),
(39, 'Espresso',                   'Kahve', NULL, 120),
(40, 'Americano',                  'Kahve', NULL, 150),
(41, 'Latte',                      'Kahve', NULL, 180),
(42, 'Aromalı Latte',              'Kahve', NULL, 190),
(43, 'Chocolate Mocha',            'Kahve', NULL, 195),
(44, 'White Chocolate Mocha',      'Kahve', NULL, 195),
(45, 'Zebra Mocha',                'Kahve', NULL, 200),
(46, 'Berry White',                'Kahve', NULL, 200),
(47, 'Flat White',                 'Kahve', NULL, 180),
(48, 'Cappuccino',                 'Kahve', NULL, 180),
-- Sıcak Çikolata - Sahlep (3)
(49, 'Sıcak Çikolata',             'İçecek', NULL, 175),
(50, 'Sıcak Beyaz Çikolata',       'İçecek', NULL, 175),
(51, 'Salep',                      'İçecek', NULL, 175),
-- Bitki Çayları (6)
(52, 'Ada Çayı',                   'İçecek', NULL, 140),
(53, 'Ihlamur',                    'İçecek', NULL, 140),
(54, 'Kış Çayı',                   'İçecek', NULL, 140),
(55, 'Nane Limon',                 'İçecek', NULL, 140),
(56, 'Papatya',                    'İçecek', NULL, 140),
(57, 'Sokak Atom',                 'İçecek', NULL, 160),
-- Soğuk Meşrubat (25)
(58, 'Pepsi Cola',                               'İçecek', NULL, 100),
(59, '7UP',                                      'İçecek', NULL, 100),
(60, 'Yedigün',                                  'İçecek', NULL, 100),
(61, 'Fuse Tea Mango',                           'İçecek', NULL, 100),
(62, 'Fuse Tea Şeftali',                         'İçecek', NULL, 100),
(63, 'Fuse Tea Karpuz',                          'İçecek', NULL, 100),
(64, 'RedBull Original',                         'İçecek', NULL, 150),
(65, 'RedBull Sugar Free',                       'İçecek', NULL, 150),
(66, 'RedBull White Edition (Hindistan Cevizi)', 'İçecek', NULL, 150),
(67, 'RedBull Peach Edition (Şeftali)',          'İçecek', NULL, 150),
(68, 'RedBull Blue Edition (Yaban Mersini)',     'İçecek', NULL, 150),
(69, 'Fındıklı Cola',                            'İçecek', NULL, 175),
(70, 'Fındıklı Meyve Suyu',                      'İçecek', NULL, 175),
(71, 'Fındıklı Redbull',                         'İçecek', NULL, 250),
(72, 'Frutti Narlı Soda',                        'İçecek', NULL, 65),
(73, 'Frutti Limonlu Soda',                      'İçecek', NULL, 65),
(74, 'Frutti Elmalı Soda',                       'İçecek', NULL, 65),
(75, 'Frutti Karpuz Çilek Soda',                 'İçecek', NULL, 65),
(76, 'Ankara Gazozu',                            'İçecek', NULL, 90),
(77, 'Bardak Meyve Suyu',                        'İçecek', NULL, 100),
(78, 'Frutti Extra Mandalina',                   'İçecek', NULL, 90),
(79, 'Frutti Extra Kavun',                       'İçecek', NULL, 90),
(80, 'Frutti Extra Orman Meyveli',               'İçecek', NULL, 90),
(81, 'Frutti Extra Armut',                       'İçecek', NULL, 90),
(82, 'Ayran',                                    'İçecek', NULL, 60),
-- Yemekler (17)
(83, 'Kaşarlı Tost',               'Yemek',  NULL,    210),
(84, 'Karışık Tost',               'Yemek',  NULL,    240),
(85, 'Kaşarlı Gözleme',            'Yemek',  NULL,    220),
(86, 'Karışık Gözleme',            'Yemek',  NULL,    250),
(87, 'Patates Kızartma',           'Yemek',  NULL,    175),
(88, 'Karışık Kızartma Tabağı',    'Yemek',  NULL,    220),
(89, 'Patso',                      'Yemek',  NULL,    175),
(90, 'Sosisli Patso',              'Yemek',  NULL,    200),
(91, 'Kumru',                      'Yemek',  NULL,    250),
(92, 'Köri Soslu Makarna',         'Yemek',  NULL,    275),
(93, 'Kremalı Kekikli Makarna',    'Yemek',  NULL,    250),
(94, 'Ekmek Arası Soslu Tavuk',    'Yemek',  'Tavuk', 275),
(95, 'Köfte Ekmek',                'Yemek',  NULL,    300),
(96, 'Köfte Servis',               'Yemek',  NULL,    350),
(97, 'Sokak Burger',               'Burger', NULL,    350),
(98, 'Kremalı Tavuk Servis',       'Yemek',  'Tavuk', 300),
(99, 'Körili Tavuk Servis',        'Yemek',  'Tavuk', 300),
-- Tatlılar (3)
(100, 'Islak Kek',                 'Tatlı', NULL, 200),
(101, 'Magnolia',                  'Tatlı', NULL, 230),
(102, 'SpoonFul',                  'Tatlı', NULL, 230),
-- Abur Cubur (6)
(103, 'Lays, Ruffles, Doritos, Çerezza', 'Atıştırmalık', NULL, 120),
(104, 'Cheetos',                         'Atıştırmalık', NULL, 75),
(105, 'Çikolatalar',                     'Atıştırmalık', NULL, 70),
(106, 'Tuzlu Fıstık',                    'Atıştırmalık', NULL, 100),
(107, 'Karışık Çerez',                   'Atıştırmalık', NULL, 250),
(108, 'Patlamış Mısır',                  'Atıştırmalık', NULL, 75),
-- Milkshake (4)
(109, 'Çikolata Milkshake',        'İçecek', NULL, 200),
(110, 'Çilek Milkshake',           'İçecek', NULL, 200),
(111, 'Muz Milkshake',             'İçecek', NULL, 200),
(112, 'Mixed Milkshake',           'İçecek', NULL, 220),
-- Frozen (9)
(113, 'Çilek Frozen',              'İçecek', NULL, 200),
(114, 'Kavun Frozen',              'İçecek', NULL, 200),
(115, 'Karpuz Frozen',             'İçecek', NULL, 200),
(116, 'Karadut Frozen',            'İçecek', NULL, 200),
(117, 'Böğürtlen Frozen',          'İçecek', NULL, 200),
(118, 'Orman Meyveli Frozen',      'İçecek', NULL, 200),
(119, 'Yeşil Elma Frozen',         'İçecek', NULL, 200),
(120, 'Mango Frozen',              'İçecek', NULL, 200),
(121, 'Muz Frozen',                'İçecek', NULL, 200),
-- Limonata (3)
(122, 'Limonata',                  'İçecek', NULL, 185),
(123, 'Çilekli Limonata',          'İçecek', NULL, 200),
(124, 'Naneli Limonata',           'İçecek', NULL, 200),
-- Sokak Spesiyalleri (3)
(125, 'Fire Ruby',                 'Spesiyal', NULL, 250),
(126, 'Atom',                      'Spesiyal', NULL, 250),
(127, 'Narlı Churchill',           'Spesiyal', NULL, 120);

-- 4) products: aynı isim + aynı kategoride ürün zaten varsa yenisi açılmaz
--    (ör. Hatipoğlu'nun 'Su' ürünü tekrar kullanılır; Kilo Tavuk'un 'Atom' mezesi
--     kategori farklı olduğu için bu ürünle birleştirilmez)
INSERT INTO products (name, category, meat_type)
SELECT t.name, t.category, t.meat_type
FROM tmp_sokak_menu t
WHERE NOT EXISTS (
    SELECT 1 FROM products p
    WHERE p.name = t.name
      AND p.category IS NOT DISTINCT FROM t.category
)
ORDER BY t.sira;

-- 5) restaurant_products: Sokak Cafe fiyatları
INSERT INTO restaurant_products
    (restaurant_id, product_id, weight_grams, price, is_available, weight_label)
SELECT
    9,
    (SELECT MIN(p.product_id) FROM products p
      WHERE p.name = t.name
        AND p.category IS NOT DISTINCT FROM t.category),
    NULL,
    t.price,
    TRUE,
    'Gramaj belirtilmemiş'
FROM tmp_sokak_menu t
ORDER BY t.sira;

-- 6) Kontrol: 127 kayıt girilmediyse her şey geri alınır
DO $$
DECLARE
    adet integer;
BEGIN
    SELECT COUNT(*) INTO adet FROM restaurant_products WHERE restaurant_id = 9;
    IF adet <> 127 THEN
        RAISE EXCEPTION 'Beklenen 127 kayıt, bulunan %. İşlem geri alınacak.', adet;
    END IF;
END $$;

COMMIT;

-- 7) Doğrulama (yalnızca okuma)
SELECT
    (SELECT COUNT(*) FROM restaurant_products WHERE restaurant_id = 9) AS sokak_cafe_kalem,
    (SELECT COUNT(*) FROM products)                                    AS toplam_urun,
    (SELECT COUNT(*) FROM restaurant_products)                         AS toplam_restoran_urun;
