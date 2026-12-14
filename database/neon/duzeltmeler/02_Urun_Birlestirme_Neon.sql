-- =====================================================================
-- OBUMU - Aynı ürünlerin birleştirilmesi (NEON)
-- 8 eski ürün adına bağlı menü kayıtları ortak ürüne taşınır. Hiçbir kayıt SİLİNMEZ.
-- Menüde görünen ad korunur: menuitem.name boşsa eski ürün adı yazılır.
-- Beklenen: 10 menü kaydı taşınır.
-- Yeni tablo ya da geçici tablo kullanılmaz.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey değişmez.
-- =====================================================================

DO $obumu$
DECLARE
    eksik    text;
    beklenen integer;
    tasinan  integer;
BEGIN
    -- Hedef ürünlerin hepsi var mı?
    SELECT string_agg(e.yeni, ', ') INTO eksik
    FROM (VALUES
        ('Şalgam Suyu',                               'Şalgam'),
        ('Şişe Su',                                   'Su'),
        ('Sade Soda',                                 'Soda'),
        ('Ayran (Sütaş Cam Şişe)',                    'Ayran'),
        ('Ayran 200 ml',                              'Ayran Küçük'),
        ('Ayran 300 ml',                              'Ayran Büyük'),
        ('Iced Americano',                            'Ice Americano'),
        ('Fuse Tea (Mango, Şeftali, Çilek, Karpuz)',  'Fuse Tea')
    ) AS e(eski, yeni)
    WHERE NOT EXISTS (SELECT 1 FROM products_product p WHERE p.name = e.yeni);
    IF eksik IS NOT NULL THEN
        RAISE EXCEPTION 'Hedef ürün bulunamadı: %. Hiçbir şey değiştirilmedi.', eksik;
    END IF;

    SELECT COUNT(*) INTO beklenen
    FROM products_menuitem m
    JOIN products_product p ON p.id = m.product_id
    JOIN (VALUES
        ('Şalgam Suyu',                               'Şalgam'),
        ('Şişe Su',                                   'Su'),
        ('Sade Soda',                                 'Soda'),
        ('Ayran (Sütaş Cam Şişe)',                    'Ayran'),
        ('Ayran 200 ml',                              'Ayran Küçük'),
        ('Ayran 300 ml',                              'Ayran Büyük'),
        ('Iced Americano',                            'Ice Americano'),
        ('Fuse Tea (Mango, Şeftali, Çilek, Karpuz)',  'Fuse Tea')
    ) AS e(eski, yeni) ON e.eski = p.name;

    UPDATE products_menuitem m
    SET name       = CASE WHEN m.name = '' THEN eski.name ELSE m.name END,
        product_id = yeni.id,
        updated_at = now()
    FROM products_product eski
    JOIN (VALUES
        ('Şalgam Suyu',                               'Şalgam'),
        ('Şişe Su',                                   'Su'),
        ('Sade Soda',                                 'Soda'),
        ('Ayran (Sütaş Cam Şişe)',                    'Ayran'),
        ('Ayran 200 ml',                              'Ayran Küçük'),
        ('Ayran 300 ml',                              'Ayran Büyük'),
        ('Iced Americano',                            'Ice Americano'),
        ('Fuse Tea (Mango, Şeftali, Çilek, Karpuz)',  'Fuse Tea')
    ) AS e(eski, yeni) ON e.eski = eski.name
    JOIN products_product yeni ON yeni.name = e.yeni
    WHERE m.product_id = eski.id;

    GET DIAGNOSTICS tasinan = ROW_COUNT;
    IF tasinan <> beklenen THEN
        RAISE EXCEPTION 'Beklenen % kayıt, taşınan %. Geri alındı.', beklenen, tasinan;
    END IF;

    RAISE NOTICE 'Ürün birleştirmesi tamam: % menü kaydı taşındı.', tasinan;
END
$obumu$;

-- Doğrulama (yalnızca okuma): taşınan kayıtlar
SELECT r.name AS restoran, m.name AS menudeki_ad, p.name AS urun, m.price AS fiyat
FROM products_menuitem m
JOIN products_product p       ON p.id = m.product_id
JOIN restaurants_restaurant r ON r.id = m.restaurant_id
WHERE m.name IN ('Şalgam Suyu','Şişe Su','Sade Soda','Ayran (Sütaş Cam Şişe)',
                 'Ayran 200 ml','Ayran 300 ml','Iced Americano',
                 'Fuse Tea (Mango, Şeftali, Çilek, Karpuz)')
ORDER BY p.name, r.name;
