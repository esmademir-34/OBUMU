-- =====================================================================
-- OBUMU - Çalışma saatleri düzeltmesi, 1. adım (NEON)
-- 1) Kırmızı Tantuni (#1): opening_hours / delivery_hours içindeki
--    "teyit bekliyor" ifadesini (parantez/tire/virgül ile birlikte) siler.
--    Saatlerin kendisine dokunmaz. Başka restorana dokunmaz.
-- 2) Yaz/kış saati olan 4 restoranın (#9, #27, #30, #33) saat yazılarını
--    SADECE GÖSTERİR (değiştirmez). Bunları bir sonraki adımda düzelteceğiz.
-- Tek DO bloğu = tek transaction; kontrol tutmazsa hiçbir şey değişmez.
-- =====================================================================

DO $obumu$
DECLARE
    eski_o text; eski_d text; yeni_o text; yeni_d text;
    desen constant text := '\s*[\(\[\-–—,;:/]*\s*teyit\s+bekl[iı]yor\s*[\)\]]*';
BEGIN
    SELECT opening_hours, delivery_hours INTO eski_o, eski_d
    FROM restaurants_restaurant
    WHERE id = 1 AND name = 'Kırmızı Tantuni';
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Kırmızı Tantuni (#1) bulunamadı. Hiçbir şey değişmedi.';
    END IF;

    yeni_o := btrim(regexp_replace(coalesce(eski_o,''), desen, '', 'gi'), ' -–—,;:');
    yeni_d := btrim(regexp_replace(coalesce(eski_d,''), desen, '', 'gi'), ' -–—,;:');

    IF yeni_o = coalesce(eski_o,'') AND yeni_d = coalesce(eski_d,'') THEN
        RAISE NOTICE 'Kırmızı Tantuni: "teyit bekliyor" ifadesi bulunamadı, değişiklik yok.';
        RETURN;
    END IF;
    IF yeni_o = '' AND coalesce(eski_o,'') <> '' THEN
        RAISE EXCEPTION 'Silme sonrası saat yazısı boş kalıyordu. Hiçbir şey değişmedi.';
    END IF;

    UPDATE restaurants_restaurant
    SET opening_hours  = CASE WHEN eski_o IS NULL THEN NULL ELSE yeni_o END,
        delivery_hours = CASE WHEN eski_d IS NULL THEN NULL ELSE yeni_d END,
        updated_at = now()
    WHERE id = 1 AND name = 'Kırmızı Tantuni';

    RAISE NOTICE 'Kırmızı Tantuni düzeltildi. ESKİ: [%]  YENİ: [%]', eski_o, yeni_o;
END
$obumu$;

-- Sonuç: 5 restoranın güncel saat yazıları (ekran görüntüsünü / metni gönder)
SELECT id, name, opening_hours, delivery_hours
FROM restaurants_restaurant
WHERE id IN (1, 9, 27, 30, 33)
ORDER BY id;
