-- =====================================================================
-- OBUMU - Restoran açıklamalarını doldurma (NEON)
-- Hedef: NEON (neondb). Yerel veritabanında ÇALIŞTIRMAYIN.
-- Sadece restaurants_restaurant.description alanını doldurur; yalnızca açıklaması BOŞ olanlarda.
-- Açıklamalar yalnızca Neon'a girilen menülerden yazıldı (uydurma bilgi yok).
-- Dolu açıklamalara ve Paşaoğlu Döner'e (id 21) dokunmaz. Yeni/geçici tablo yok.
-- Tek DO bloğu = tek transaction: bir kontrol tutmazsa hiçbir şey değişmez.
-- Geri almak gerekirse: bu dosyadaki id'ler için description = '' yapılır.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    bos integer;
BEGIN
    -- 1) 34 restoran aynı numara ve adla var mı?
    SELECT COUNT(*) INTO n
    FROM restaurants_restaurant r
    JOIN (VALUES
        (1, 'Kırmızı Tantuni', 'Et ve tavuk tantuni çeşitleri ile tavuk döner, Antakya döner ve servis döner.'),
        (2, 'Ciğerci Ramazan', 'Izgara et, ciğer, kebap ve tavuk servis/dürüm; et ve tavuk tantuni; paça ve mercimek çorbası.'),
        (3, 'Katık Döner', 'Et ve tavuk döner ağırlıklı menü: Antakya, Bazuka ve Zurna döner, iskender, sarma beyti ve tantuni çeşitleri.'),
        (4, 'Rozzo Burger', 'Et ve tavuk burger çeşitleri; burgerler farklı gramaj seçenekleriyle sunuluyor, mini burger menüleri de var.'),
        (5, 'Meşhur Tantunici Kasım Usta', 'Et ve tavuk tantuni (somun, lavaş, açık, yoğurtlu) ile mercimek ve paça çorbası.'),
        (6, 'Fetih 1453', 'Kahvaltı, makarna, çorba, pasta ve tatlı çeşitleri ile geniş kahve ve içecek menüsü sunan kafe.'),
        (7, 'Efso Tantuni Döner', 'Et ve tavuk tantuni çeşitleri, tavuk döner ve pilav üstü seçenekler.'),
        (8, 'Hatipoğlu Şef Döner', 'Tavuk ve et döner, Antakya, Bazuka ve Zurna döner ile et ve tavuk tantuni.'),
        (9, 'Sokak Cafe', 'Türk kahvesi, espresso bazlı ve soğuk kahveler, geniş içecek menüsü; tost, gözleme ve atıştırmalıklar.'),
        (10, 'Ciğerci Bahattin', 'Ciğer, Adana kebap, kuşbaşı ve tavuk şiş servis/dürüm; paça ve mercimek çorbası, mumbar.'),
        (11, 'Chef Kebap & Kaburga & Büryan', 'Kebap, kaburga ve büryan; ızgara çeşitleri, dürümler, güveç, sac kavurma ve tantuni.'),
        (12, 'İnci Midye Kokoreç Erdemli', 'Kokoreç çeşitleri, midye, mumbar, şırdan, köfte ve sucuk.'),
        (13, 'Ciğerci Berkan', 'Adana kebap, ciğer, kuşbaşı ve tavuk şiş servis ile dürüm çeşitleri.'),
        (14, 'Meşhur Konyalı Çorbacı Ali Usta', 'Paça, işkembe, mercimek ve tavuk çorbası; kavurma, et haşlama, sulu yemek ve döner çeşitleri.'),
        (15, 'Mansuroğlu Döner Erdemli Şube', 'Antakya ve Zurna döner, tavuk döner porsiyon, pilav üstü döner ve vejetaryen dürüm.'),
        (16, 'Maydonoz Döner Mersin Erdemli', 'Tavuk ve et döner çeşitleri, Maytako, Mayburrito, döner burger ve pide; paylaşımlık menüler, tatlı ve dondurma.'),
        (17, 'Erdemli Dönerium', 'Tavuk döner, rokalı sarımsaklı döner dürüm, pilav üstü döner ile et ve tavuk tantuni.'),
        (18, 'Beyoğlu Kavurmacısı Erdemli', 'Et ve tavuk kavurma; porsiyon ve dürüm olarak.'),
        (19, 'Klas Tantuni', 'Et tantuni ile tavuk döner ve pilav üstü tavuk döner.'),
        (20, 'Miranda Restaurant', 'Et ve tavuk tantuni, Antakya, Bazuka ve Zurna döner, iskender, patso ve ayranlı menüler.'),
        (22, 'Maresta Pizza', 'İtalyan mutfağı: pizza, makarna, salata ve sandviç çeşitleri; tatlı ve kahve.'),
        (23, 'Erdemli Umut Döner Tantuni', 'Et ve tavuk döner ile tantuni (pide, çift pide, lavaş, somun), iskender, köfte ve pilav üstü seçenekler.'),
        (24, 'Uğrak Tantuni & Döner', 'Et ve tavuk tantuni, tavuk döner, pilav üstü döner, çorba çeşitleri ve kuru fasulye pilav.'),
        (25, 'Kıyma Kebap Restaurant', 'Kıyma, ciğer, kuşbaşı, kaburga, tavuk şiş ve kanat; porsiyon ve dürüm, farklı gramaj seçenekleriyle.'),
        (26, 'Devran Döner', 'Tavuk döner, pilav üstü döner ile et ve tavuk tantuni.'),
        (27, 'Atom Dünyası', 'Atom, avokado, muzlu süt ve meyve suları; gözleme, börek, tost ve sıkma.'),
        (28, 'Umut Lahmacun Fırını', 'Lahmacun (klasik, Urfa ve Antep usulü) ve pide çeşitleri.'),
        (29, 'Meze Mangal Kilo Tavuk Restaurant', 'Kilo tavuk ve tavuk çeşitleri (kanat, incik, külbastı, tavuk köfte); geniş meze ve salata seçenekleri.'),
        (30, 'Köşem Restoran', 'Sulu yemek, ızgara (Adana kebap, tavuk şiş), et kavurma, Kilis tava, tas kebabı, lahmacun ve çorba.'),
        (31, 'Harbi Tantuni Döner Çorba', 'Et ve tavuk tantuni, döner dürüm ve servis, mercimek ve paça çorbası.'),
        (32, 'Çiğköfteci Ömer Usta', 'Çiğ köfte porsiyon ve dürüm çeşitleri (farklı gramajlarda), ayran ve şalgam seçenekleri.'),
        (33, 'Poyraz Lokantası', 'Sulu yemek, ızgara (kebap, ciğer şiş, kuşbaşı, tavuk şiş), kilo tavuk ve çorba çeşitleri.'),
        (34, 'Erdemli Lokantası', 'Ev yemekleri ve sulu yemekler, ızgara, pide, lahmacun, çorba ve sütlaç.'),
        (35, 'Koçaş Tantuni', 'Et ve tavuk tantuni çeşitleri (somun, açık, yoğurtlu).')
    ) AS v(id, name, aciklama) ON r.id = v.id AND r.name = v.name;
    IF n <> 34 THEN
        RAISE EXCEPTION 'Numara/ad eşleşmesi 34 değil, % çıktı. Hiçbir şey değişmedi.', n;
    END IF;

    -- 2) Dolu açıklamanın üzerine yazılmaz: sadece boş olanlar sayılır ve güncellenir
    SELECT COUNT(*) INTO bos
    FROM restaurants_restaurant
    WHERE id IN (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35)
      AND (description IS NULL OR description = '');

    -- 3) Güncelleme
    UPDATE restaurants_restaurant r
    SET description = v.aciklama,
        updated_at  = now()
    FROM (VALUES
        (1, 'Kırmızı Tantuni', 'Et ve tavuk tantuni çeşitleri ile tavuk döner, Antakya döner ve servis döner.'),
        (2, 'Ciğerci Ramazan', 'Izgara et, ciğer, kebap ve tavuk servis/dürüm; et ve tavuk tantuni; paça ve mercimek çorbası.'),
        (3, 'Katık Döner', 'Et ve tavuk döner ağırlıklı menü: Antakya, Bazuka ve Zurna döner, iskender, sarma beyti ve tantuni çeşitleri.'),
        (4, 'Rozzo Burger', 'Et ve tavuk burger çeşitleri; burgerler farklı gramaj seçenekleriyle sunuluyor, mini burger menüleri de var.'),
        (5, 'Meşhur Tantunici Kasım Usta', 'Et ve tavuk tantuni (somun, lavaş, açık, yoğurtlu) ile mercimek ve paça çorbası.'),
        (6, 'Fetih 1453', 'Kahvaltı, makarna, çorba, pasta ve tatlı çeşitleri ile geniş kahve ve içecek menüsü sunan kafe.'),
        (7, 'Efso Tantuni Döner', 'Et ve tavuk tantuni çeşitleri, tavuk döner ve pilav üstü seçenekler.'),
        (8, 'Hatipoğlu Şef Döner', 'Tavuk ve et döner, Antakya, Bazuka ve Zurna döner ile et ve tavuk tantuni.'),
        (9, 'Sokak Cafe', 'Türk kahvesi, espresso bazlı ve soğuk kahveler, geniş içecek menüsü; tost, gözleme ve atıştırmalıklar.'),
        (10, 'Ciğerci Bahattin', 'Ciğer, Adana kebap, kuşbaşı ve tavuk şiş servis/dürüm; paça ve mercimek çorbası, mumbar.'),
        (11, 'Chef Kebap & Kaburga & Büryan', 'Kebap, kaburga ve büryan; ızgara çeşitleri, dürümler, güveç, sac kavurma ve tantuni.'),
        (12, 'İnci Midye Kokoreç Erdemli', 'Kokoreç çeşitleri, midye, mumbar, şırdan, köfte ve sucuk.'),
        (13, 'Ciğerci Berkan', 'Adana kebap, ciğer, kuşbaşı ve tavuk şiş servis ile dürüm çeşitleri.'),
        (14, 'Meşhur Konyalı Çorbacı Ali Usta', 'Paça, işkembe, mercimek ve tavuk çorbası; kavurma, et haşlama, sulu yemek ve döner çeşitleri.'),
        (15, 'Mansuroğlu Döner Erdemli Şube', 'Antakya ve Zurna döner, tavuk döner porsiyon, pilav üstü döner ve vejetaryen dürüm.'),
        (16, 'Maydonoz Döner Mersin Erdemli', 'Tavuk ve et döner çeşitleri, Maytako, Mayburrito, döner burger ve pide; paylaşımlık menüler, tatlı ve dondurma.'),
        (17, 'Erdemli Dönerium', 'Tavuk döner, rokalı sarımsaklı döner dürüm, pilav üstü döner ile et ve tavuk tantuni.'),
        (18, 'Beyoğlu Kavurmacısı Erdemli', 'Et ve tavuk kavurma; porsiyon ve dürüm olarak.'),
        (19, 'Klas Tantuni', 'Et tantuni ile tavuk döner ve pilav üstü tavuk döner.'),
        (20, 'Miranda Restaurant', 'Et ve tavuk tantuni, Antakya, Bazuka ve Zurna döner, iskender, patso ve ayranlı menüler.'),
        (22, 'Maresta Pizza', 'İtalyan mutfağı: pizza, makarna, salata ve sandviç çeşitleri; tatlı ve kahve.'),
        (23, 'Erdemli Umut Döner Tantuni', 'Et ve tavuk döner ile tantuni (pide, çift pide, lavaş, somun), iskender, köfte ve pilav üstü seçenekler.'),
        (24, 'Uğrak Tantuni & Döner', 'Et ve tavuk tantuni, tavuk döner, pilav üstü döner, çorba çeşitleri ve kuru fasulye pilav.'),
        (25, 'Kıyma Kebap Restaurant', 'Kıyma, ciğer, kuşbaşı, kaburga, tavuk şiş ve kanat; porsiyon ve dürüm, farklı gramaj seçenekleriyle.'),
        (26, 'Devran Döner', 'Tavuk döner, pilav üstü döner ile et ve tavuk tantuni.'),
        (27, 'Atom Dünyası', 'Atom, avokado, muzlu süt ve meyve suları; gözleme, börek, tost ve sıkma.'),
        (28, 'Umut Lahmacun Fırını', 'Lahmacun (klasik, Urfa ve Antep usulü) ve pide çeşitleri.'),
        (29, 'Meze Mangal Kilo Tavuk Restaurant', 'Kilo tavuk ve tavuk çeşitleri (kanat, incik, külbastı, tavuk köfte); geniş meze ve salata seçenekleri.'),
        (30, 'Köşem Restoran', 'Sulu yemek, ızgara (Adana kebap, tavuk şiş), et kavurma, Kilis tava, tas kebabı, lahmacun ve çorba.'),
        (31, 'Harbi Tantuni Döner Çorba', 'Et ve tavuk tantuni, döner dürüm ve servis, mercimek ve paça çorbası.'),
        (32, 'Çiğköfteci Ömer Usta', 'Çiğ köfte porsiyon ve dürüm çeşitleri (farklı gramajlarda), ayran ve şalgam seçenekleri.'),
        (33, 'Poyraz Lokantası', 'Sulu yemek, ızgara (kebap, ciğer şiş, kuşbaşı, tavuk şiş), kilo tavuk ve çorba çeşitleri.'),
        (34, 'Erdemli Lokantası', 'Ev yemekleri ve sulu yemekler, ızgara, pide, lahmacun, çorba ve sütlaç.'),
        (35, 'Koçaş Tantuni', 'Et ve tavuk tantuni çeşitleri (somun, açık, yoğurtlu).')
    ) AS v(id, name, aciklama)
    WHERE r.id = v.id AND r.name = v.name
      AND (r.description IS NULL OR r.description = '');
    GET DIAGNOSTICS n = ROW_COUNT;
    IF n <> bos THEN
        RAISE EXCEPTION 'Güncellenen satır (%) boş açıklama sayısıyla (%) aynı değil. Hiçbir şey değişmedi.', n, bos;
    END IF;

    RAISE NOTICE 'Açıklamalar tamam: % restoran güncellendi.', n;
END
$obumu$;

-- Kontrol: aciklamasi_eksik sadece 0 ya da 1 (Paşaoğlu) olmalı
SELECT id, name, description FROM restaurants_restaurant ORDER BY id;

SELECT COUNT(*) AS aciklamasi_eksik
FROM restaurants_restaurant
WHERE description IS NULL OR description = '';
