-- =====================================================================
-- OBUMU - Maydonoz Döner Mersin Erdemli menüsü (restaurant_id = 16) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 76 kalem. Kaynak: 2 menü fotoğrafı (fiyat değişim tarihi 04.09.2026). Gramajı menüde yazanlarda grams dolu. Soslar, cheddar ilavesi, ekstra döner ve 'farkla' yükseltmeleri ek ücret olduğu için girilmedi.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 16 AND name = 'Maydonoz Döner Mersin Erdemli') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 16 Maydonoz Döner Mersin Erdemli değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 16) THEN
        RAISE EXCEPTION 'Maydonoz Döner Mersin Erdemli için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Kankamla Menü (2 Kişilik)', 'Menü', 705::numeric, NULL::integer, 'Kankamla: 2 Tavuk Döner Medium Dürüm + 2 Külah Patates + 2 Pepsi Zero Sugar 33 cl'),
        (2, 'Çekirdek Ailemle Menü (3 Kişilik)', 'Menü', 905::numeric, NULL::integer, 'Çekirdek Ailemle: 2 Tavuk Döner Medium Dürüm + 1 Tavuk Döner Burger + 2 Külah Patates + Pepsi Zero Sugar 1 L'),
        (3, 'Doritos''lu Combo', 'Menü', 390::numeric, NULL::integer, 'Doritos''lu Combo: 1 Tavuk Maytako + 1 Et Maytako'),
        (4, 'Çocuk Menüsü', 'Menü', 375::numeric, 75::integer, 'Çocuklara Özel: 75 gr Tavuk Döner Burger + Patates Kızartması + Lipton Ice Tea'),
        (5, 'Tavuk Maytako', 'Döner', 165::numeric, 50::integer, 'Doritos''lu Maytako (Tavuk)'),
        (6, 'Et Maytako', 'Döner', 270::numeric, 50::integer, 'Doritos''lu Maytako (Et)'),
        (7, 'Tavuk Maytako', 'Döner', 295::numeric, 100::integer, '2''li Doritos''lu Maytako (Tavuk)'),
        (8, 'Et Maytako', 'Döner', 485::numeric, 100::integer, '2''li Doritos''lu Maytako (Et)'),
        (9, 'Tavuk Döner', 'Döner', 230::numeric, 75::integer, 'Tavuk Döner Dürüm Medium'),
        (10, 'Et Döner Dürüm', 'Döner', 350::numeric, 75::integer, 'Et Döner Dürüm Medium'),
        (11, 'Tavuk Döner', 'Döner', 270::numeric, 100::integer, 'Tavuk Döner Dürüm Large'),
        (12, 'Et Döner Dürüm', 'Döner', 430::numeric, 100::integer, 'Et Döner Dürüm Large'),
        (13, 'Tavuk Döner', 'Döner', 330::numeric, 125::integer, 'Tavuk Döner Dürüm XLarge'),
        (14, 'Et Döner Dürüm', 'Döner', 490::numeric, 125::integer, 'Et Döner Dürüm XLarge'),
        (15, 'Mayburrito Klasik', 'Döner', 445::numeric, 150::integer, ''),
        (16, 'Mayburrito Pilavlı', 'Döner', 465::numeric, 150::integer, ''),
        (17, 'Mayburrito Cheddarlı', 'Döner', 465::numeric, 150::integer, ''),
        (18, 'Tavuk Döner Pide', 'Döner', 230::numeric, 75::integer, 'Maypide (Tavuk)'),
        (19, 'Et Döner Pide', 'Döner', 350::numeric, 75::integer, 'Maypide (Et)'),
        (20, 'Tavuk Tombik Sandviç', 'Sandviç', 190::numeric, 50::integer, 'Tombik Sandviç (Tavuk)'),
        (21, 'Et Tombik Sandviç', 'Sandviç', 275::numeric, 50::integer, 'Tombik Sandviç (Et)'),
        (22, 'Tavuk Döner Burger', 'Burger', 230::numeric, 75::integer, 'Mayburger Tavuk Döner'),
        (23, 'Tenders Burger', 'Burger', 230::numeric, 90::integer, 'Mayburger Tenders'),
        (24, 'Et Döner Burger', 'Burger', 350::numeric, 75::integer, 'Mayburger Et Döner'),
        (25, 'Tavuk Döner Porsiyon', 'Döner', 290::numeric, 100::integer, 'Porsiyon (Tavuk)'),
        (26, 'Et Döner Porsiyon', 'Döner', 425::numeric, 100::integer, 'Porsiyon (Et)'),
        (27, 'Pilav Üstü Tavuk Döner', 'Döner', 310::numeric, 100::integer, 'Pilav Üstü (Tavuk)'),
        (28, 'Pilav Üstü Et Döner', 'Döner', 450::numeric, 100::integer, 'Pilav Üstü (Et)'),
        (29, 'Tavuk İskender', 'Döner', 320::numeric, 100::integer, 'İskender (Tavuk)'),
        (30, 'Et İskender', 'Döner', 485::numeric, 100::integer, 'İskender (Et)'),
        (31, 'Tavuk Sarma Beyti', 'Döner', 320::numeric, 100::integer, 'Beyti (Tavuk)'),
        (32, 'Et Sarma Beyti', 'Döner', 485::numeric, 100::integer, 'Beyti (Et)'),
        (33, 'Atıştırmalık Tabak', 'Atıştırmalık', 210::numeric, 370::integer, ''),
        (34, 'Patates Kızartma', 'Yemek', 90::numeric, 110::integer, 'Külah Patates Kızartması'),
        (35, 'Patates Kızartma', 'Yemek', 150::numeric, 220::integer, '2''li Külah Patates Kızartması'),
        (36, 'Soğan Halkası', 'Atıştırmalık', 60::numeric, NULL::integer, 'Soğan Halkası 5''li'),
        (37, 'Soğan Halkası', 'Atıştırmalık', 80::numeric, NULL::integer, 'Soğan Halkası 8''li'),
        (38, 'Çorba', 'Çorba', 110::numeric, NULL::integer, 'Çorba (300 ml)'),
        (39, 'Mozzarella Stick', 'Atıştırmalık', 60::numeric, NULL::integer, 'Mozzarella Stick 2''li'),
        (40, 'Mozzarella Stick', 'Atıştırmalık', 100::numeric, NULL::integer, 'Mozzarella Stick 4''lü'),
        (41, 'Kumpir Topları', 'Atıştırmalık', 65::numeric, NULL::integer, 'Kumpir Topları 2''li'),
        (42, 'Kumpir Topları', 'Atıştırmalık', 110::numeric, NULL::integer, 'Kumpir Topları 4''lü'),
        (43, 'Mac''n Cheese Topları', 'Atıştırmalık', 60::numeric, NULL::integer, 'Mac''n Cheese Topları 2''li'),
        (44, 'Mac''n Cheese Topları', 'Atıştırmalık', 110::numeric, NULL::integer, 'Mac''n Cheese Topları 4''lü'),
        (45, 'Silindir Kroket', 'Atıştırmalık', 70::numeric, NULL::integer, 'Silindir Kroket 5''li'),
        (46, 'Silindir Kroket', 'Atıştırmalık', 115::numeric, NULL::integer, 'Silindir Kroket 8''li'),
        (47, 'Fırın Sütlaç', 'Tatlı', 160::numeric, NULL::integer, ''),
        (48, 'Katmer Tatlısı', 'Tatlı', 200::numeric, NULL::integer, ''),
        (49, 'Cup Pasta Çikolatalı', 'Tatlı', 160::numeric, 130::integer, ''),
        (50, 'Cup Pasta Frambuazlı', 'Tatlı', 160::numeric, 130::integer, ''),
        (51, 'Cup Pasta Karamelli', 'Tatlı', 160::numeric, 130::integer, ''),
        (52, 'Cup Pasta Limonlu', 'Tatlı', 160::numeric, 130::integer, ''),
        (53, 'Cup Pasta Fıstıklı', 'Tatlı', 160::numeric, 130::integer, ''),
        (54, 'Maraş Usulü Cup', 'Dondurma', 60::numeric, NULL::integer, ''),
        (55, 'Maraş Usulü Dilim', 'Dondurma', 65::numeric, NULL::integer, ''),
        (56, 'Carte d''Or Meyve', 'Dondurma', 70::numeric, NULL::integer, ''),
        (57, 'Carte d''Or Çikolata', 'Dondurma', 70::numeric, NULL::integer, ''),
        (58, 'Magnum Mini Badem', 'Dondurma', 70::numeric, NULL::integer, ''),
        (59, 'Magnum Mini Cookie', 'Dondurma', 70::numeric, NULL::integer, ''),
        (60, 'Pepsi Zero Sugar', 'İçecek', 95::numeric, NULL::integer, 'Pepsi Zero Sugar 33 cl'),
        (61, 'Pepsi Cola', 'İçecek', 95::numeric, NULL::integer, 'Pepsi 33 cl'),
        (62, 'Yedigün', 'İçecek', 95::numeric, NULL::integer, 'Yedigün 33 cl'),
        (63, '7Up/Fruko', 'İçecek', 95::numeric, NULL::integer, '7Up / Fruko 33 cl'),
        (64, 'Lipton Ice Tea', 'İçecek', 95::numeric, NULL::integer, 'Lipton Ice Tea 33 cl'),
        (65, 'Tropicana', 'İçecek', 95::numeric, NULL::integer, 'Tropicana 33 cl'),
        (66, 'Ayran Büyük', 'İçecek', 50::numeric, NULL::integer, 'Büyük Ayran 27 cl'),
        (67, 'Ayran Küçük', 'İçecek', 45::numeric, NULL::integer, 'Küçük Ayran 17 cl'),
        (68, 'Meyveli Soda', 'İçecek', 50::numeric, NULL::integer, ''),
        (69, 'Soda', 'İçecek', 45::numeric, NULL::integer, ''),
        (70, 'Şalgam Suyu', 'İçecek', 60::numeric, NULL::integer, ''),
        (71, 'Su', 'İçecek', 25::numeric, NULL::integer, 'Su 50 cl'),
        (72, '1 L Pepsi Zero Sugar', 'İçecek', 125::numeric, NULL::integer, ''),
        (73, '1 L Pepsi', 'İçecek', 125::numeric, NULL::integer, ''),
        (74, '1 L Yedigün', 'İçecek', 125::numeric, NULL::integer, ''),
        (75, '1 L 7Up/Fruko', 'İçecek', 125::numeric, NULL::integer, ''),
        (76, '1 L Ayran', 'İçecek', 115::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p  ON p.name = v.product_name
    JOIN products_category c ON c.id = p.category_id
    WHERE c.name <> v.category;
    IF hatali IS NOT NULL THEN
        RAISE EXCEPTION 'Kategori uyuşmazlığı: %', hatali;
    END IF;

    -- 4) Eksik kategoriler
    INSERT INTO products_category (name)
    SELECT DISTINCT v.category
    FROM (VALUES
        (1, 'Kankamla Menü (2 Kişilik)', 'Menü', 705::numeric, NULL::integer, 'Kankamla: 2 Tavuk Döner Medium Dürüm + 2 Külah Patates + 2 Pepsi Zero Sugar 33 cl'),
        (2, 'Çekirdek Ailemle Menü (3 Kişilik)', 'Menü', 905::numeric, NULL::integer, 'Çekirdek Ailemle: 2 Tavuk Döner Medium Dürüm + 1 Tavuk Döner Burger + 2 Külah Patates + Pepsi Zero Sugar 1 L'),
        (3, 'Doritos''lu Combo', 'Menü', 390::numeric, NULL::integer, 'Doritos''lu Combo: 1 Tavuk Maytako + 1 Et Maytako'),
        (4, 'Çocuk Menüsü', 'Menü', 375::numeric, 75::integer, 'Çocuklara Özel: 75 gr Tavuk Döner Burger + Patates Kızartması + Lipton Ice Tea'),
        (5, 'Tavuk Maytako', 'Döner', 165::numeric, 50::integer, 'Doritos''lu Maytako (Tavuk)'),
        (6, 'Et Maytako', 'Döner', 270::numeric, 50::integer, 'Doritos''lu Maytako (Et)'),
        (7, 'Tavuk Maytako', 'Döner', 295::numeric, 100::integer, '2''li Doritos''lu Maytako (Tavuk)'),
        (8, 'Et Maytako', 'Döner', 485::numeric, 100::integer, '2''li Doritos''lu Maytako (Et)'),
        (9, 'Tavuk Döner', 'Döner', 230::numeric, 75::integer, 'Tavuk Döner Dürüm Medium'),
        (10, 'Et Döner Dürüm', 'Döner', 350::numeric, 75::integer, 'Et Döner Dürüm Medium'),
        (11, 'Tavuk Döner', 'Döner', 270::numeric, 100::integer, 'Tavuk Döner Dürüm Large'),
        (12, 'Et Döner Dürüm', 'Döner', 430::numeric, 100::integer, 'Et Döner Dürüm Large'),
        (13, 'Tavuk Döner', 'Döner', 330::numeric, 125::integer, 'Tavuk Döner Dürüm XLarge'),
        (14, 'Et Döner Dürüm', 'Döner', 490::numeric, 125::integer, 'Et Döner Dürüm XLarge'),
        (15, 'Mayburrito Klasik', 'Döner', 445::numeric, 150::integer, ''),
        (16, 'Mayburrito Pilavlı', 'Döner', 465::numeric, 150::integer, ''),
        (17, 'Mayburrito Cheddarlı', 'Döner', 465::numeric, 150::integer, ''),
        (18, 'Tavuk Döner Pide', 'Döner', 230::numeric, 75::integer, 'Maypide (Tavuk)'),
        (19, 'Et Döner Pide', 'Döner', 350::numeric, 75::integer, 'Maypide (Et)'),
        (20, 'Tavuk Tombik Sandviç', 'Sandviç', 190::numeric, 50::integer, 'Tombik Sandviç (Tavuk)'),
        (21, 'Et Tombik Sandviç', 'Sandviç', 275::numeric, 50::integer, 'Tombik Sandviç (Et)'),
        (22, 'Tavuk Döner Burger', 'Burger', 230::numeric, 75::integer, 'Mayburger Tavuk Döner'),
        (23, 'Tenders Burger', 'Burger', 230::numeric, 90::integer, 'Mayburger Tenders'),
        (24, 'Et Döner Burger', 'Burger', 350::numeric, 75::integer, 'Mayburger Et Döner'),
        (25, 'Tavuk Döner Porsiyon', 'Döner', 290::numeric, 100::integer, 'Porsiyon (Tavuk)'),
        (26, 'Et Döner Porsiyon', 'Döner', 425::numeric, 100::integer, 'Porsiyon (Et)'),
        (27, 'Pilav Üstü Tavuk Döner', 'Döner', 310::numeric, 100::integer, 'Pilav Üstü (Tavuk)'),
        (28, 'Pilav Üstü Et Döner', 'Döner', 450::numeric, 100::integer, 'Pilav Üstü (Et)'),
        (29, 'Tavuk İskender', 'Döner', 320::numeric, 100::integer, 'İskender (Tavuk)'),
        (30, 'Et İskender', 'Döner', 485::numeric, 100::integer, 'İskender (Et)'),
        (31, 'Tavuk Sarma Beyti', 'Döner', 320::numeric, 100::integer, 'Beyti (Tavuk)'),
        (32, 'Et Sarma Beyti', 'Döner', 485::numeric, 100::integer, 'Beyti (Et)'),
        (33, 'Atıştırmalık Tabak', 'Atıştırmalık', 210::numeric, 370::integer, ''),
        (34, 'Patates Kızartma', 'Yemek', 90::numeric, 110::integer, 'Külah Patates Kızartması'),
        (35, 'Patates Kızartma', 'Yemek', 150::numeric, 220::integer, '2''li Külah Patates Kızartması'),
        (36, 'Soğan Halkası', 'Atıştırmalık', 60::numeric, NULL::integer, 'Soğan Halkası 5''li'),
        (37, 'Soğan Halkası', 'Atıştırmalık', 80::numeric, NULL::integer, 'Soğan Halkası 8''li'),
        (38, 'Çorba', 'Çorba', 110::numeric, NULL::integer, 'Çorba (300 ml)'),
        (39, 'Mozzarella Stick', 'Atıştırmalık', 60::numeric, NULL::integer, 'Mozzarella Stick 2''li'),
        (40, 'Mozzarella Stick', 'Atıştırmalık', 100::numeric, NULL::integer, 'Mozzarella Stick 4''lü'),
        (41, 'Kumpir Topları', 'Atıştırmalık', 65::numeric, NULL::integer, 'Kumpir Topları 2''li'),
        (42, 'Kumpir Topları', 'Atıştırmalık', 110::numeric, NULL::integer, 'Kumpir Topları 4''lü'),
        (43, 'Mac''n Cheese Topları', 'Atıştırmalık', 60::numeric, NULL::integer, 'Mac''n Cheese Topları 2''li'),
        (44, 'Mac''n Cheese Topları', 'Atıştırmalık', 110::numeric, NULL::integer, 'Mac''n Cheese Topları 4''lü'),
        (45, 'Silindir Kroket', 'Atıştırmalık', 70::numeric, NULL::integer, 'Silindir Kroket 5''li'),
        (46, 'Silindir Kroket', 'Atıştırmalık', 115::numeric, NULL::integer, 'Silindir Kroket 8''li'),
        (47, 'Fırın Sütlaç', 'Tatlı', 160::numeric, NULL::integer, ''),
        (48, 'Katmer Tatlısı', 'Tatlı', 200::numeric, NULL::integer, ''),
        (49, 'Cup Pasta Çikolatalı', 'Tatlı', 160::numeric, 130::integer, ''),
        (50, 'Cup Pasta Frambuazlı', 'Tatlı', 160::numeric, 130::integer, ''),
        (51, 'Cup Pasta Karamelli', 'Tatlı', 160::numeric, 130::integer, ''),
        (52, 'Cup Pasta Limonlu', 'Tatlı', 160::numeric, 130::integer, ''),
        (53, 'Cup Pasta Fıstıklı', 'Tatlı', 160::numeric, 130::integer, ''),
        (54, 'Maraş Usulü Cup', 'Dondurma', 60::numeric, NULL::integer, ''),
        (55, 'Maraş Usulü Dilim', 'Dondurma', 65::numeric, NULL::integer, ''),
        (56, 'Carte d''Or Meyve', 'Dondurma', 70::numeric, NULL::integer, ''),
        (57, 'Carte d''Or Çikolata', 'Dondurma', 70::numeric, NULL::integer, ''),
        (58, 'Magnum Mini Badem', 'Dondurma', 70::numeric, NULL::integer, ''),
        (59, 'Magnum Mini Cookie', 'Dondurma', 70::numeric, NULL::integer, ''),
        (60, 'Pepsi Zero Sugar', 'İçecek', 95::numeric, NULL::integer, 'Pepsi Zero Sugar 33 cl'),
        (61, 'Pepsi Cola', 'İçecek', 95::numeric, NULL::integer, 'Pepsi 33 cl'),
        (62, 'Yedigün', 'İçecek', 95::numeric, NULL::integer, 'Yedigün 33 cl'),
        (63, '7Up/Fruko', 'İçecek', 95::numeric, NULL::integer, '7Up / Fruko 33 cl'),
        (64, 'Lipton Ice Tea', 'İçecek', 95::numeric, NULL::integer, 'Lipton Ice Tea 33 cl'),
        (65, 'Tropicana', 'İçecek', 95::numeric, NULL::integer, 'Tropicana 33 cl'),
        (66, 'Ayran Büyük', 'İçecek', 50::numeric, NULL::integer, 'Büyük Ayran 27 cl'),
        (67, 'Ayran Küçük', 'İçecek', 45::numeric, NULL::integer, 'Küçük Ayran 17 cl'),
        (68, 'Meyveli Soda', 'İçecek', 50::numeric, NULL::integer, ''),
        (69, 'Soda', 'İçecek', 45::numeric, NULL::integer, ''),
        (70, 'Şalgam Suyu', 'İçecek', 60::numeric, NULL::integer, ''),
        (71, 'Su', 'İçecek', 25::numeric, NULL::integer, 'Su 50 cl'),
        (72, '1 L Pepsi Zero Sugar', 'İçecek', 125::numeric, NULL::integer, ''),
        (73, '1 L Pepsi', 'İçecek', 125::numeric, NULL::integer, ''),
        (74, '1 L Yedigün', 'İçecek', 125::numeric, NULL::integer, ''),
        (75, '1 L 7Up/Fruko', 'İçecek', 125::numeric, NULL::integer, ''),
        (76, '1 L Ayran', 'İçecek', 115::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Kankamla Menü (2 Kişilik)', 'Menü', 705::numeric, NULL::integer, 'Kankamla: 2 Tavuk Döner Medium Dürüm + 2 Külah Patates + 2 Pepsi Zero Sugar 33 cl'),
        (2, 'Çekirdek Ailemle Menü (3 Kişilik)', 'Menü', 905::numeric, NULL::integer, 'Çekirdek Ailemle: 2 Tavuk Döner Medium Dürüm + 1 Tavuk Döner Burger + 2 Külah Patates + Pepsi Zero Sugar 1 L'),
        (3, 'Doritos''lu Combo', 'Menü', 390::numeric, NULL::integer, 'Doritos''lu Combo: 1 Tavuk Maytako + 1 Et Maytako'),
        (4, 'Çocuk Menüsü', 'Menü', 375::numeric, 75::integer, 'Çocuklara Özel: 75 gr Tavuk Döner Burger + Patates Kızartması + Lipton Ice Tea'),
        (5, 'Tavuk Maytako', 'Döner', 165::numeric, 50::integer, 'Doritos''lu Maytako (Tavuk)'),
        (6, 'Et Maytako', 'Döner', 270::numeric, 50::integer, 'Doritos''lu Maytako (Et)'),
        (7, 'Tavuk Maytako', 'Döner', 295::numeric, 100::integer, '2''li Doritos''lu Maytako (Tavuk)'),
        (8, 'Et Maytako', 'Döner', 485::numeric, 100::integer, '2''li Doritos''lu Maytako (Et)'),
        (9, 'Tavuk Döner', 'Döner', 230::numeric, 75::integer, 'Tavuk Döner Dürüm Medium'),
        (10, 'Et Döner Dürüm', 'Döner', 350::numeric, 75::integer, 'Et Döner Dürüm Medium'),
        (11, 'Tavuk Döner', 'Döner', 270::numeric, 100::integer, 'Tavuk Döner Dürüm Large'),
        (12, 'Et Döner Dürüm', 'Döner', 430::numeric, 100::integer, 'Et Döner Dürüm Large'),
        (13, 'Tavuk Döner', 'Döner', 330::numeric, 125::integer, 'Tavuk Döner Dürüm XLarge'),
        (14, 'Et Döner Dürüm', 'Döner', 490::numeric, 125::integer, 'Et Döner Dürüm XLarge'),
        (15, 'Mayburrito Klasik', 'Döner', 445::numeric, 150::integer, ''),
        (16, 'Mayburrito Pilavlı', 'Döner', 465::numeric, 150::integer, ''),
        (17, 'Mayburrito Cheddarlı', 'Döner', 465::numeric, 150::integer, ''),
        (18, 'Tavuk Döner Pide', 'Döner', 230::numeric, 75::integer, 'Maypide (Tavuk)'),
        (19, 'Et Döner Pide', 'Döner', 350::numeric, 75::integer, 'Maypide (Et)'),
        (20, 'Tavuk Tombik Sandviç', 'Sandviç', 190::numeric, 50::integer, 'Tombik Sandviç (Tavuk)'),
        (21, 'Et Tombik Sandviç', 'Sandviç', 275::numeric, 50::integer, 'Tombik Sandviç (Et)'),
        (22, 'Tavuk Döner Burger', 'Burger', 230::numeric, 75::integer, 'Mayburger Tavuk Döner'),
        (23, 'Tenders Burger', 'Burger', 230::numeric, 90::integer, 'Mayburger Tenders'),
        (24, 'Et Döner Burger', 'Burger', 350::numeric, 75::integer, 'Mayburger Et Döner'),
        (25, 'Tavuk Döner Porsiyon', 'Döner', 290::numeric, 100::integer, 'Porsiyon (Tavuk)'),
        (26, 'Et Döner Porsiyon', 'Döner', 425::numeric, 100::integer, 'Porsiyon (Et)'),
        (27, 'Pilav Üstü Tavuk Döner', 'Döner', 310::numeric, 100::integer, 'Pilav Üstü (Tavuk)'),
        (28, 'Pilav Üstü Et Döner', 'Döner', 450::numeric, 100::integer, 'Pilav Üstü (Et)'),
        (29, 'Tavuk İskender', 'Döner', 320::numeric, 100::integer, 'İskender (Tavuk)'),
        (30, 'Et İskender', 'Döner', 485::numeric, 100::integer, 'İskender (Et)'),
        (31, 'Tavuk Sarma Beyti', 'Döner', 320::numeric, 100::integer, 'Beyti (Tavuk)'),
        (32, 'Et Sarma Beyti', 'Döner', 485::numeric, 100::integer, 'Beyti (Et)'),
        (33, 'Atıştırmalık Tabak', 'Atıştırmalık', 210::numeric, 370::integer, ''),
        (34, 'Patates Kızartma', 'Yemek', 90::numeric, 110::integer, 'Külah Patates Kızartması'),
        (35, 'Patates Kızartma', 'Yemek', 150::numeric, 220::integer, '2''li Külah Patates Kızartması'),
        (36, 'Soğan Halkası', 'Atıştırmalık', 60::numeric, NULL::integer, 'Soğan Halkası 5''li'),
        (37, 'Soğan Halkası', 'Atıştırmalık', 80::numeric, NULL::integer, 'Soğan Halkası 8''li'),
        (38, 'Çorba', 'Çorba', 110::numeric, NULL::integer, 'Çorba (300 ml)'),
        (39, 'Mozzarella Stick', 'Atıştırmalık', 60::numeric, NULL::integer, 'Mozzarella Stick 2''li'),
        (40, 'Mozzarella Stick', 'Atıştırmalık', 100::numeric, NULL::integer, 'Mozzarella Stick 4''lü'),
        (41, 'Kumpir Topları', 'Atıştırmalık', 65::numeric, NULL::integer, 'Kumpir Topları 2''li'),
        (42, 'Kumpir Topları', 'Atıştırmalık', 110::numeric, NULL::integer, 'Kumpir Topları 4''lü'),
        (43, 'Mac''n Cheese Topları', 'Atıştırmalık', 60::numeric, NULL::integer, 'Mac''n Cheese Topları 2''li'),
        (44, 'Mac''n Cheese Topları', 'Atıştırmalık', 110::numeric, NULL::integer, 'Mac''n Cheese Topları 4''lü'),
        (45, 'Silindir Kroket', 'Atıştırmalık', 70::numeric, NULL::integer, 'Silindir Kroket 5''li'),
        (46, 'Silindir Kroket', 'Atıştırmalık', 115::numeric, NULL::integer, 'Silindir Kroket 8''li'),
        (47, 'Fırın Sütlaç', 'Tatlı', 160::numeric, NULL::integer, ''),
        (48, 'Katmer Tatlısı', 'Tatlı', 200::numeric, NULL::integer, ''),
        (49, 'Cup Pasta Çikolatalı', 'Tatlı', 160::numeric, 130::integer, ''),
        (50, 'Cup Pasta Frambuazlı', 'Tatlı', 160::numeric, 130::integer, ''),
        (51, 'Cup Pasta Karamelli', 'Tatlı', 160::numeric, 130::integer, ''),
        (52, 'Cup Pasta Limonlu', 'Tatlı', 160::numeric, 130::integer, ''),
        (53, 'Cup Pasta Fıstıklı', 'Tatlı', 160::numeric, 130::integer, ''),
        (54, 'Maraş Usulü Cup', 'Dondurma', 60::numeric, NULL::integer, ''),
        (55, 'Maraş Usulü Dilim', 'Dondurma', 65::numeric, NULL::integer, ''),
        (56, 'Carte d''Or Meyve', 'Dondurma', 70::numeric, NULL::integer, ''),
        (57, 'Carte d''Or Çikolata', 'Dondurma', 70::numeric, NULL::integer, ''),
        (58, 'Magnum Mini Badem', 'Dondurma', 70::numeric, NULL::integer, ''),
        (59, 'Magnum Mini Cookie', 'Dondurma', 70::numeric, NULL::integer, ''),
        (60, 'Pepsi Zero Sugar', 'İçecek', 95::numeric, NULL::integer, 'Pepsi Zero Sugar 33 cl'),
        (61, 'Pepsi Cola', 'İçecek', 95::numeric, NULL::integer, 'Pepsi 33 cl'),
        (62, 'Yedigün', 'İçecek', 95::numeric, NULL::integer, 'Yedigün 33 cl'),
        (63, '7Up/Fruko', 'İçecek', 95::numeric, NULL::integer, '7Up / Fruko 33 cl'),
        (64, 'Lipton Ice Tea', 'İçecek', 95::numeric, NULL::integer, 'Lipton Ice Tea 33 cl'),
        (65, 'Tropicana', 'İçecek', 95::numeric, NULL::integer, 'Tropicana 33 cl'),
        (66, 'Ayran Büyük', 'İçecek', 50::numeric, NULL::integer, 'Büyük Ayran 27 cl'),
        (67, 'Ayran Küçük', 'İçecek', 45::numeric, NULL::integer, 'Küçük Ayran 17 cl'),
        (68, 'Meyveli Soda', 'İçecek', 50::numeric, NULL::integer, ''),
        (69, 'Soda', 'İçecek', 45::numeric, NULL::integer, ''),
        (70, 'Şalgam Suyu', 'İçecek', 60::numeric, NULL::integer, ''),
        (71, 'Su', 'İçecek', 25::numeric, NULL::integer, 'Su 50 cl'),
        (72, '1 L Pepsi Zero Sugar', 'İçecek', 125::numeric, NULL::integer, ''),
        (73, '1 L Pepsi', 'İçecek', 125::numeric, NULL::integer, ''),
        (74, '1 L Yedigün', 'İçecek', 125::numeric, NULL::integer, ''),
        (75, '1 L 7Up/Fruko', 'İçecek', 125::numeric, NULL::integer, ''),
        (76, '1 L Ayran', 'İçecek', 115::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 16, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Kankamla Menü (2 Kişilik)', 'Menü', 705::numeric, NULL::integer, 'Kankamla: 2 Tavuk Döner Medium Dürüm + 2 Külah Patates + 2 Pepsi Zero Sugar 33 cl'),
        (2, 'Çekirdek Ailemle Menü (3 Kişilik)', 'Menü', 905::numeric, NULL::integer, 'Çekirdek Ailemle: 2 Tavuk Döner Medium Dürüm + 1 Tavuk Döner Burger + 2 Külah Patates + Pepsi Zero Sugar 1 L'),
        (3, 'Doritos''lu Combo', 'Menü', 390::numeric, NULL::integer, 'Doritos''lu Combo: 1 Tavuk Maytako + 1 Et Maytako'),
        (4, 'Çocuk Menüsü', 'Menü', 375::numeric, 75::integer, 'Çocuklara Özel: 75 gr Tavuk Döner Burger + Patates Kızartması + Lipton Ice Tea'),
        (5, 'Tavuk Maytako', 'Döner', 165::numeric, 50::integer, 'Doritos''lu Maytako (Tavuk)'),
        (6, 'Et Maytako', 'Döner', 270::numeric, 50::integer, 'Doritos''lu Maytako (Et)'),
        (7, 'Tavuk Maytako', 'Döner', 295::numeric, 100::integer, '2''li Doritos''lu Maytako (Tavuk)'),
        (8, 'Et Maytako', 'Döner', 485::numeric, 100::integer, '2''li Doritos''lu Maytako (Et)'),
        (9, 'Tavuk Döner', 'Döner', 230::numeric, 75::integer, 'Tavuk Döner Dürüm Medium'),
        (10, 'Et Döner Dürüm', 'Döner', 350::numeric, 75::integer, 'Et Döner Dürüm Medium'),
        (11, 'Tavuk Döner', 'Döner', 270::numeric, 100::integer, 'Tavuk Döner Dürüm Large'),
        (12, 'Et Döner Dürüm', 'Döner', 430::numeric, 100::integer, 'Et Döner Dürüm Large'),
        (13, 'Tavuk Döner', 'Döner', 330::numeric, 125::integer, 'Tavuk Döner Dürüm XLarge'),
        (14, 'Et Döner Dürüm', 'Döner', 490::numeric, 125::integer, 'Et Döner Dürüm XLarge'),
        (15, 'Mayburrito Klasik', 'Döner', 445::numeric, 150::integer, ''),
        (16, 'Mayburrito Pilavlı', 'Döner', 465::numeric, 150::integer, ''),
        (17, 'Mayburrito Cheddarlı', 'Döner', 465::numeric, 150::integer, ''),
        (18, 'Tavuk Döner Pide', 'Döner', 230::numeric, 75::integer, 'Maypide (Tavuk)'),
        (19, 'Et Döner Pide', 'Döner', 350::numeric, 75::integer, 'Maypide (Et)'),
        (20, 'Tavuk Tombik Sandviç', 'Sandviç', 190::numeric, 50::integer, 'Tombik Sandviç (Tavuk)'),
        (21, 'Et Tombik Sandviç', 'Sandviç', 275::numeric, 50::integer, 'Tombik Sandviç (Et)'),
        (22, 'Tavuk Döner Burger', 'Burger', 230::numeric, 75::integer, 'Mayburger Tavuk Döner'),
        (23, 'Tenders Burger', 'Burger', 230::numeric, 90::integer, 'Mayburger Tenders'),
        (24, 'Et Döner Burger', 'Burger', 350::numeric, 75::integer, 'Mayburger Et Döner'),
        (25, 'Tavuk Döner Porsiyon', 'Döner', 290::numeric, 100::integer, 'Porsiyon (Tavuk)'),
        (26, 'Et Döner Porsiyon', 'Döner', 425::numeric, 100::integer, 'Porsiyon (Et)'),
        (27, 'Pilav Üstü Tavuk Döner', 'Döner', 310::numeric, 100::integer, 'Pilav Üstü (Tavuk)'),
        (28, 'Pilav Üstü Et Döner', 'Döner', 450::numeric, 100::integer, 'Pilav Üstü (Et)'),
        (29, 'Tavuk İskender', 'Döner', 320::numeric, 100::integer, 'İskender (Tavuk)'),
        (30, 'Et İskender', 'Döner', 485::numeric, 100::integer, 'İskender (Et)'),
        (31, 'Tavuk Sarma Beyti', 'Döner', 320::numeric, 100::integer, 'Beyti (Tavuk)'),
        (32, 'Et Sarma Beyti', 'Döner', 485::numeric, 100::integer, 'Beyti (Et)'),
        (33, 'Atıştırmalık Tabak', 'Atıştırmalık', 210::numeric, 370::integer, ''),
        (34, 'Patates Kızartma', 'Yemek', 90::numeric, 110::integer, 'Külah Patates Kızartması'),
        (35, 'Patates Kızartma', 'Yemek', 150::numeric, 220::integer, '2''li Külah Patates Kızartması'),
        (36, 'Soğan Halkası', 'Atıştırmalık', 60::numeric, NULL::integer, 'Soğan Halkası 5''li'),
        (37, 'Soğan Halkası', 'Atıştırmalık', 80::numeric, NULL::integer, 'Soğan Halkası 8''li'),
        (38, 'Çorba', 'Çorba', 110::numeric, NULL::integer, 'Çorba (300 ml)'),
        (39, 'Mozzarella Stick', 'Atıştırmalık', 60::numeric, NULL::integer, 'Mozzarella Stick 2''li'),
        (40, 'Mozzarella Stick', 'Atıştırmalık', 100::numeric, NULL::integer, 'Mozzarella Stick 4''lü'),
        (41, 'Kumpir Topları', 'Atıştırmalık', 65::numeric, NULL::integer, 'Kumpir Topları 2''li'),
        (42, 'Kumpir Topları', 'Atıştırmalık', 110::numeric, NULL::integer, 'Kumpir Topları 4''lü'),
        (43, 'Mac''n Cheese Topları', 'Atıştırmalık', 60::numeric, NULL::integer, 'Mac''n Cheese Topları 2''li'),
        (44, 'Mac''n Cheese Topları', 'Atıştırmalık', 110::numeric, NULL::integer, 'Mac''n Cheese Topları 4''lü'),
        (45, 'Silindir Kroket', 'Atıştırmalık', 70::numeric, NULL::integer, 'Silindir Kroket 5''li'),
        (46, 'Silindir Kroket', 'Atıştırmalık', 115::numeric, NULL::integer, 'Silindir Kroket 8''li'),
        (47, 'Fırın Sütlaç', 'Tatlı', 160::numeric, NULL::integer, ''),
        (48, 'Katmer Tatlısı', 'Tatlı', 200::numeric, NULL::integer, ''),
        (49, 'Cup Pasta Çikolatalı', 'Tatlı', 160::numeric, 130::integer, ''),
        (50, 'Cup Pasta Frambuazlı', 'Tatlı', 160::numeric, 130::integer, ''),
        (51, 'Cup Pasta Karamelli', 'Tatlı', 160::numeric, 130::integer, ''),
        (52, 'Cup Pasta Limonlu', 'Tatlı', 160::numeric, 130::integer, ''),
        (53, 'Cup Pasta Fıstıklı', 'Tatlı', 160::numeric, 130::integer, ''),
        (54, 'Maraş Usulü Cup', 'Dondurma', 60::numeric, NULL::integer, ''),
        (55, 'Maraş Usulü Dilim', 'Dondurma', 65::numeric, NULL::integer, ''),
        (56, 'Carte d''Or Meyve', 'Dondurma', 70::numeric, NULL::integer, ''),
        (57, 'Carte d''Or Çikolata', 'Dondurma', 70::numeric, NULL::integer, ''),
        (58, 'Magnum Mini Badem', 'Dondurma', 70::numeric, NULL::integer, ''),
        (59, 'Magnum Mini Cookie', 'Dondurma', 70::numeric, NULL::integer, ''),
        (60, 'Pepsi Zero Sugar', 'İçecek', 95::numeric, NULL::integer, 'Pepsi Zero Sugar 33 cl'),
        (61, 'Pepsi Cola', 'İçecek', 95::numeric, NULL::integer, 'Pepsi 33 cl'),
        (62, 'Yedigün', 'İçecek', 95::numeric, NULL::integer, 'Yedigün 33 cl'),
        (63, '7Up/Fruko', 'İçecek', 95::numeric, NULL::integer, '7Up / Fruko 33 cl'),
        (64, 'Lipton Ice Tea', 'İçecek', 95::numeric, NULL::integer, 'Lipton Ice Tea 33 cl'),
        (65, 'Tropicana', 'İçecek', 95::numeric, NULL::integer, 'Tropicana 33 cl'),
        (66, 'Ayran Büyük', 'İçecek', 50::numeric, NULL::integer, 'Büyük Ayran 27 cl'),
        (67, 'Ayran Küçük', 'İçecek', 45::numeric, NULL::integer, 'Küçük Ayran 17 cl'),
        (68, 'Meyveli Soda', 'İçecek', 50::numeric, NULL::integer, ''),
        (69, 'Soda', 'İçecek', 45::numeric, NULL::integer, ''),
        (70, 'Şalgam Suyu', 'İçecek', 60::numeric, NULL::integer, ''),
        (71, 'Su', 'İçecek', 25::numeric, NULL::integer, 'Su 50 cl'),
        (72, '1 L Pepsi Zero Sugar', 'İçecek', 125::numeric, NULL::integer, ''),
        (73, '1 L Pepsi', 'İçecek', 125::numeric, NULL::integer, ''),
        (74, '1 L Yedigün', 'İçecek', 125::numeric, NULL::integer, ''),
        (75, '1 L 7Up/Fruko', 'İçecek', 125::numeric, NULL::integer, ''),
        (76, '1 L Ayran', 'İçecek', 115::numeric, NULL::integer, '')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 16;
    IF n <> 76 THEN
        RAISE EXCEPTION 'Beklenen 76 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Maydonoz Döner Mersin Erdemli: 76 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 16
ORDER BY m.id;
