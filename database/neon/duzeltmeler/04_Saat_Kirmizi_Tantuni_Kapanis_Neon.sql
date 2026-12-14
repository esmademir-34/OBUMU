-- OBUMU - Kırmızı Tantuni (#1) kapanış saati (NEON) - 14.12.2026
-- "Her gün 09:00 - 22:00 / 00:00" yazısı Açelya'nın kararıyla "Her gün 09:00 - 00:00" yapıldı.
-- Sadece yazı tam olarak eski hâlindeyse değişir. Açelya Neon'da çalıştırdı (UPDATE 1).
UPDATE restaurants_restaurant
SET opening_hours = 'Her gün 09:00 - 00:00',
    updated_at = now()
WHERE id = 1
  AND name = 'Kırmızı Tantuni'
  AND opening_hours = 'Her gün 09:00 - 22:00 / 00:00';

SELECT id, name, opening_hours
FROM restaurants_restaurant
WHERE id = 1;
