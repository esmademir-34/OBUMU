-- =====================================================================
-- OBUMU - Kola birleştirmesi (NEON)
-- 'Kutu Kola', 'Şişe Kola' ve 'Coca-Cola' ürünlerine bağlı menü kayıtları
-- ortak 'Kola' ürününe taşınır. Hiçbir kayıt SİLİNMEZ.
-- Menüde görünen ad korunur: menuitem.name boşsa eski ürün adı (ör. 'Kutu Kola') yazılır.
-- Ayrı kalanlar: 1 L Kola, 2,5 L Kola, Coca-Cola Zero, Pepsi ürünleri, Kola-Fanta-Soğuk Çay.
-- Eski ürün satırları (Kutu Kola vb.) products_product tablosunda kalır, sadece menüye bağlı olmaz.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey değişmez.
-- =====================================================================

DO $obumu$
DECLARE
    kola_id   bigint;
    beklenen  integer;
    tasinan   integer;
BEGIN
    SELECT id INTO kola_id FROM products_product WHERE name = 'Kola';
    IF kola_id IS NULL THEN
        RAISE EXCEPTION '''Kola'' ürünü bulunamadı. Hiçbir şey değiştirilmedi.';
    END IF;

    SELECT COUNT(*) INTO beklenen
    FROM products_menuitem m
    JOIN products_product p ON p.id = m.product_id
    WHERE p.name IN ('Kutu Kola', 'Şişe Kola', 'Coca-Cola');

    UPDATE products_menuitem m
    SET name       = CASE WHEN m.name = '' THEN p.name ELSE m.name END,
        product_id = kola_id,
        updated_at = now()
    FROM products_product p
    WHERE p.id = m.product_id
      AND p.name IN ('Kutu Kola', 'Şişe Kola', 'Coca-Cola');

    GET DIAGNOSTICS tasinan = ROW_COUNT;
    IF tasinan <> beklenen THEN
        RAISE EXCEPTION 'Beklenen % kayıt, taşınan %. Geri alındı.', beklenen, tasinan;
    END IF;

    RAISE NOTICE 'Kola birleştirmesi tamam: % menü kaydı Kola ürününe taşındı.', tasinan;
END
$obumu$;

-- Doğrulama (yalnızca okuma): Kola ürününe bağlı tüm menü kayıtları
SELECT r.name AS restoran, m.name AS menudeki_ad, m.price AS fiyat
FROM products_menuitem m
JOIN products_product p        ON p.id = m.product_id
JOIN restaurants_restaurant r  ON r.id = m.restaurant_id
WHERE p.name = 'Kola'
ORDER BY m.price, r.name;
