-- =====================================================================
-- OBUMU - Maresta Pizza menüsü (restaurant_id = 22) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- 59 kalem. Kaynak: menü fotoğrafı (13.12.2026). Gramaj yok -> grams NULL. menuitem.name = menüdeki Türkçe/İtalyanca tam ad.
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = 22 AND name = 'Maresta Pizza') THEN
        RAISE EXCEPTION 'restaurants_restaurant id = 22 Maresta Pizza değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = 22) THEN
        RAISE EXCEPTION 'Maresta Pizza için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
    FROM (VALUES
        (1, 'Çocuk Dörtlüsü Pizza', 'Pizza', 480::numeric, NULL::integer, 'Çocuk Dörtlüsü / Kids Gusto'),
        (2, 'Akdeniz Pizza', 'Pizza', 460::numeric, NULL::integer, 'Pizza Mediterranea / Akdeniz Pizza'),
        (3, 'Peperonili Pizza', 'Pizza', 480::numeric, NULL::integer, 'Peperonili Pizza / Pizza Peperoni'),
        (4, 'MorMare Pizza', 'Pizza', 530::numeric, NULL::integer, 'MorMare Pizza / Pizza Viola'),
        (5, 'Stracciatella Pizza', 'Pizza', 530::numeric, NULL::integer, 'Pizza Stracciatella'),
        (6, 'Sebzeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Sebzeli Pizza / Pizza Verdure'),
        (7, 'Hindi Fümeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Hindi Fümeli Pizza / Pizza Tacchino'),
        (8, 'Deniz Mahsüllü Pizza', 'Pizza', 530::numeric, NULL::integer, 'Deniz Mahsüllü Pizza / Pizza Di Mare'),
        (9, 'Burratalı & Fıstıklı Pizza', 'Pizza', 630::numeric, NULL::integer, 'Burratalı & Fıstıklı Pizza / Pistacchio & Burrata'),
        (10, 'Dana Tiftikli Pizza', 'Pizza', 600::numeric, NULL::integer, 'Dana Tiftikli Pizza (Manzo) / Rustico Manzo'),
        (11, 'Kavurmalı Patlıcanlı Pizza', 'Pizza', 500::numeric, NULL::integer, 'Kavurmalı Patlıcanlı Pizza / Melanzane'),
        (12, 'Margherita Pizza', 'Pizza', 410::numeric, NULL::integer, 'Margherita Pizza / Margherita'),
        (13, 'Dört Peynirli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Dört Peynirli Pizza / Quattro Formaggi'),
        (14, 'Kremalı Mantarlı Pizza', 'Pizza', 460::numeric, NULL::integer, 'Kremalı Mantarlı Pizza / Bianca al Funghi'),
        (15, 'Kremalı Dana Füme Etli Pizza', 'Pizza', 480::numeric, NULL::integer, 'Kremalı Dana Füme Etli Pizza / Affumicata con Panna'),
        (16, 'Kasap Sucuklu Pizza', 'Pizza', 480::numeric, NULL::integer, 'Kasap Sucuklu Pizza / Turco'),
        (17, 'Kavurmalı Kasap Sucuklu Jalapenolu Pizza', 'Pizza', 510::numeric, NULL::integer, 'Kavurmalı, Kasap Sucuklu, Jalapenolu / Turkish Napolitana'),
        (18, 'Pestolu Pizza', 'Pizza', 460::numeric, NULL::integer, 'Pestolu Pizza / Pizza al Pesto'),
        (19, 'Tavuk Fümeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Tavuk Fümeli Pizza / Pizza Pollo'),
        (20, 'Dana Baconlu Pizza', 'Pizza', 480::numeric, NULL::integer, 'Dana Baconlu Pizza / Pizza al Bacon'),
        (21, 'Burratalı Pizza', 'Pizza', 580::numeric, NULL::integer, 'Burratalı Pizza / Pizza Burrata'),
        (22, 'Stracotto Makarna', 'Yemek', 330::numeric, NULL::integer, 'Stracotto Makarna / Stracotto alla Parmigiana'),
        (23, 'Sebzeli Makarna', 'Yemek', 330::numeric, NULL::integer, 'Sebzeli Makarna / Verdure Fresche'),
        (24, '5 Peynirli İtalyan Mantısı', 'Yemek', 370::numeric, NULL::integer, '5 Peynirli İtalyan Mantısı / Ravioli Formaggi'),
        (25, 'Deniz Mahsüllü Makarna', 'Yemek', 390::numeric, NULL::integer, 'Deniz Mahsüllü Makarna / Pasta Di Mare'),
        (26, 'Bolonez Soslu Makarna', 'Yemek', 350::numeric, NULL::integer, 'Bolonez Soslu Makarna / Pasta alla Bolognese'),
        (27, 'Pesto Soslu Makarna', 'Yemek', 330::numeric, NULL::integer, 'Pesto Soslu Makarna / Pesto Fresco'),
        (28, 'Körili Tavuklu Makarna', 'Yemek', 330::numeric, NULL::integer, 'Körili Tavuklu Makarna / Curry Cremoso'),
        (29, 'Kremalı Fettuccine Makarna', 'Yemek', 330::numeric, NULL::integer, 'Kremalı Fettuccine Makarna / Fettuccine Alfredo'),
        (30, 'Napoliten Soslu Makarna', 'Yemek', 320::numeric, NULL::integer, 'Napoliten Soslu Makarna / Tagliatelle alla Bolognese'),
        (31, 'Burratalı & Fıstıklı Panzarotti', 'Sandviç', 450::numeric, NULL::integer, ''),
        (32, 'Dana Baconlu Panzarotti', 'Sandviç', 420::numeric, NULL::integer, 'Dana Baconlu Panzarotti / Bacon Speciale'),
        (33, 'Hindi Fümeli Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Hindi Fümeli Panzarotti / Tacchino'),
        (34, 'Tavuk Fümeli Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Tavuk Fümeli Panzarotti / Pollo'),
        (35, 'Akdeniz Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Akdeniz Panzarottisi / Mediterraneo'),
        (36, 'Akdeniz Salatası', 'Salata', 300::numeric, NULL::integer, 'Akdeniz Salatası / Insalata Mediterranea'),
        (37, 'Burratalı Salata', 'Salata', 460::numeric, NULL::integer, 'Burratalı Salata / Burrata Rustica'),
        (38, 'Tavuk & Mevsim Meyveli Sezar Salata', 'Salata', 330::numeric, NULL::integer, ''),
        (39, 'Pesto ve Roka Salatası', 'Salata', 320::numeric, NULL::integer, 'Pesto ve Roka Salatası / Rucola al Pesto'),
        (40, 'Panna Cotta', 'Tatlı', 270::numeric, NULL::integer, 'Panna Cotta alla Vaniglia'),
        (41, 'Limon Soslu İtalyan Cheesecake', 'Tatlı', 240::numeric, NULL::integer, 'El Yapımı Limon Soslu İtalyan Cheesecake'),
        (42, 'Tiramisu', 'Tatlı', 310::numeric, NULL::integer, 'Tiramisu / Dolce Tiramisu'),
        (43, 'Americano', 'Kahve', 140::numeric, NULL::integer, ''),
        (44, 'Ice Americano', 'Kahve', 150::numeric, NULL::integer, ''),
        (45, 'Long Black', 'Kahve', 150::numeric, NULL::integer, ''),
        (46, 'Latte', 'Kahve', 160::numeric, NULL::integer, ''),
        (47, 'Ice Latte', 'Kahve', 170::numeric, NULL::integer, ''),
        (48, 'Cappuccino', 'Kahve', 170::numeric, NULL::integer, ''),
        (49, 'Macchiato', 'Kahve', 170::numeric, NULL::integer, ''),
        (50, 'Türk Kahvesi', 'Kahve', 150::numeric, NULL::integer, ''),
        (51, 'Espresso', 'Kahve', 110::numeric, NULL::integer, ''),
        (52, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (53, 'Coca-Cola', 'İçecek', 80::numeric, NULL::integer, ''),
        (54, 'Coca-Cola Zero', 'İçecek', 80::numeric, NULL::integer, ''),
        (55, 'Sprite', 'İçecek', 80::numeric, NULL::integer, ''),
        (56, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (57, 'Soğuk Çaylar', 'İçecek', 80::numeric, NULL::integer, ''),
        (58, 'Maden Suyu', 'İçecek', 50::numeric, NULL::integer, ''),
        (59, 'Su', 'İçecek', 30::numeric, NULL::integer, 'Sade Su')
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
        (1, 'Çocuk Dörtlüsü Pizza', 'Pizza', 480::numeric, NULL::integer, 'Çocuk Dörtlüsü / Kids Gusto'),
        (2, 'Akdeniz Pizza', 'Pizza', 460::numeric, NULL::integer, 'Pizza Mediterranea / Akdeniz Pizza'),
        (3, 'Peperonili Pizza', 'Pizza', 480::numeric, NULL::integer, 'Peperonili Pizza / Pizza Peperoni'),
        (4, 'MorMare Pizza', 'Pizza', 530::numeric, NULL::integer, 'MorMare Pizza / Pizza Viola'),
        (5, 'Stracciatella Pizza', 'Pizza', 530::numeric, NULL::integer, 'Pizza Stracciatella'),
        (6, 'Sebzeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Sebzeli Pizza / Pizza Verdure'),
        (7, 'Hindi Fümeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Hindi Fümeli Pizza / Pizza Tacchino'),
        (8, 'Deniz Mahsüllü Pizza', 'Pizza', 530::numeric, NULL::integer, 'Deniz Mahsüllü Pizza / Pizza Di Mare'),
        (9, 'Burratalı & Fıstıklı Pizza', 'Pizza', 630::numeric, NULL::integer, 'Burratalı & Fıstıklı Pizza / Pistacchio & Burrata'),
        (10, 'Dana Tiftikli Pizza', 'Pizza', 600::numeric, NULL::integer, 'Dana Tiftikli Pizza (Manzo) / Rustico Manzo'),
        (11, 'Kavurmalı Patlıcanlı Pizza', 'Pizza', 500::numeric, NULL::integer, 'Kavurmalı Patlıcanlı Pizza / Melanzane'),
        (12, 'Margherita Pizza', 'Pizza', 410::numeric, NULL::integer, 'Margherita Pizza / Margherita'),
        (13, 'Dört Peynirli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Dört Peynirli Pizza / Quattro Formaggi'),
        (14, 'Kremalı Mantarlı Pizza', 'Pizza', 460::numeric, NULL::integer, 'Kremalı Mantarlı Pizza / Bianca al Funghi'),
        (15, 'Kremalı Dana Füme Etli Pizza', 'Pizza', 480::numeric, NULL::integer, 'Kremalı Dana Füme Etli Pizza / Affumicata con Panna'),
        (16, 'Kasap Sucuklu Pizza', 'Pizza', 480::numeric, NULL::integer, 'Kasap Sucuklu Pizza / Turco'),
        (17, 'Kavurmalı Kasap Sucuklu Jalapenolu Pizza', 'Pizza', 510::numeric, NULL::integer, 'Kavurmalı, Kasap Sucuklu, Jalapenolu / Turkish Napolitana'),
        (18, 'Pestolu Pizza', 'Pizza', 460::numeric, NULL::integer, 'Pestolu Pizza / Pizza al Pesto'),
        (19, 'Tavuk Fümeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Tavuk Fümeli Pizza / Pizza Pollo'),
        (20, 'Dana Baconlu Pizza', 'Pizza', 480::numeric, NULL::integer, 'Dana Baconlu Pizza / Pizza al Bacon'),
        (21, 'Burratalı Pizza', 'Pizza', 580::numeric, NULL::integer, 'Burratalı Pizza / Pizza Burrata'),
        (22, 'Stracotto Makarna', 'Yemek', 330::numeric, NULL::integer, 'Stracotto Makarna / Stracotto alla Parmigiana'),
        (23, 'Sebzeli Makarna', 'Yemek', 330::numeric, NULL::integer, 'Sebzeli Makarna / Verdure Fresche'),
        (24, '5 Peynirli İtalyan Mantısı', 'Yemek', 370::numeric, NULL::integer, '5 Peynirli İtalyan Mantısı / Ravioli Formaggi'),
        (25, 'Deniz Mahsüllü Makarna', 'Yemek', 390::numeric, NULL::integer, 'Deniz Mahsüllü Makarna / Pasta Di Mare'),
        (26, 'Bolonez Soslu Makarna', 'Yemek', 350::numeric, NULL::integer, 'Bolonez Soslu Makarna / Pasta alla Bolognese'),
        (27, 'Pesto Soslu Makarna', 'Yemek', 330::numeric, NULL::integer, 'Pesto Soslu Makarna / Pesto Fresco'),
        (28, 'Körili Tavuklu Makarna', 'Yemek', 330::numeric, NULL::integer, 'Körili Tavuklu Makarna / Curry Cremoso'),
        (29, 'Kremalı Fettuccine Makarna', 'Yemek', 330::numeric, NULL::integer, 'Kremalı Fettuccine Makarna / Fettuccine Alfredo'),
        (30, 'Napoliten Soslu Makarna', 'Yemek', 320::numeric, NULL::integer, 'Napoliten Soslu Makarna / Tagliatelle alla Bolognese'),
        (31, 'Burratalı & Fıstıklı Panzarotti', 'Sandviç', 450::numeric, NULL::integer, ''),
        (32, 'Dana Baconlu Panzarotti', 'Sandviç', 420::numeric, NULL::integer, 'Dana Baconlu Panzarotti / Bacon Speciale'),
        (33, 'Hindi Fümeli Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Hindi Fümeli Panzarotti / Tacchino'),
        (34, 'Tavuk Fümeli Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Tavuk Fümeli Panzarotti / Pollo'),
        (35, 'Akdeniz Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Akdeniz Panzarottisi / Mediterraneo'),
        (36, 'Akdeniz Salatası', 'Salata', 300::numeric, NULL::integer, 'Akdeniz Salatası / Insalata Mediterranea'),
        (37, 'Burratalı Salata', 'Salata', 460::numeric, NULL::integer, 'Burratalı Salata / Burrata Rustica'),
        (38, 'Tavuk & Mevsim Meyveli Sezar Salata', 'Salata', 330::numeric, NULL::integer, ''),
        (39, 'Pesto ve Roka Salatası', 'Salata', 320::numeric, NULL::integer, 'Pesto ve Roka Salatası / Rucola al Pesto'),
        (40, 'Panna Cotta', 'Tatlı', 270::numeric, NULL::integer, 'Panna Cotta alla Vaniglia'),
        (41, 'Limon Soslu İtalyan Cheesecake', 'Tatlı', 240::numeric, NULL::integer, 'El Yapımı Limon Soslu İtalyan Cheesecake'),
        (42, 'Tiramisu', 'Tatlı', 310::numeric, NULL::integer, 'Tiramisu / Dolce Tiramisu'),
        (43, 'Americano', 'Kahve', 140::numeric, NULL::integer, ''),
        (44, 'Ice Americano', 'Kahve', 150::numeric, NULL::integer, ''),
        (45, 'Long Black', 'Kahve', 150::numeric, NULL::integer, ''),
        (46, 'Latte', 'Kahve', 160::numeric, NULL::integer, ''),
        (47, 'Ice Latte', 'Kahve', 170::numeric, NULL::integer, ''),
        (48, 'Cappuccino', 'Kahve', 170::numeric, NULL::integer, ''),
        (49, 'Macchiato', 'Kahve', 170::numeric, NULL::integer, ''),
        (50, 'Türk Kahvesi', 'Kahve', 150::numeric, NULL::integer, ''),
        (51, 'Espresso', 'Kahve', 110::numeric, NULL::integer, ''),
        (52, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (53, 'Coca-Cola', 'İçecek', 80::numeric, NULL::integer, ''),
        (54, 'Coca-Cola Zero', 'İçecek', 80::numeric, NULL::integer, ''),
        (55, 'Sprite', 'İçecek', 80::numeric, NULL::integer, ''),
        (56, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (57, 'Soğuk Çaylar', 'İçecek', 80::numeric, NULL::integer, ''),
        (58, 'Maden Suyu', 'İçecek', 50::numeric, NULL::integer, ''),
        (59, 'Su', 'İçecek', 30::numeric, NULL::integer, 'Sade Su')
    ) AS v(sira, product_name, category, price, grams, own_name)
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
    FROM (VALUES
        (1, 'Çocuk Dörtlüsü Pizza', 'Pizza', 480::numeric, NULL::integer, 'Çocuk Dörtlüsü / Kids Gusto'),
        (2, 'Akdeniz Pizza', 'Pizza', 460::numeric, NULL::integer, 'Pizza Mediterranea / Akdeniz Pizza'),
        (3, 'Peperonili Pizza', 'Pizza', 480::numeric, NULL::integer, 'Peperonili Pizza / Pizza Peperoni'),
        (4, 'MorMare Pizza', 'Pizza', 530::numeric, NULL::integer, 'MorMare Pizza / Pizza Viola'),
        (5, 'Stracciatella Pizza', 'Pizza', 530::numeric, NULL::integer, 'Pizza Stracciatella'),
        (6, 'Sebzeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Sebzeli Pizza / Pizza Verdure'),
        (7, 'Hindi Fümeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Hindi Fümeli Pizza / Pizza Tacchino'),
        (8, 'Deniz Mahsüllü Pizza', 'Pizza', 530::numeric, NULL::integer, 'Deniz Mahsüllü Pizza / Pizza Di Mare'),
        (9, 'Burratalı & Fıstıklı Pizza', 'Pizza', 630::numeric, NULL::integer, 'Burratalı & Fıstıklı Pizza / Pistacchio & Burrata'),
        (10, 'Dana Tiftikli Pizza', 'Pizza', 600::numeric, NULL::integer, 'Dana Tiftikli Pizza (Manzo) / Rustico Manzo'),
        (11, 'Kavurmalı Patlıcanlı Pizza', 'Pizza', 500::numeric, NULL::integer, 'Kavurmalı Patlıcanlı Pizza / Melanzane'),
        (12, 'Margherita Pizza', 'Pizza', 410::numeric, NULL::integer, 'Margherita Pizza / Margherita'),
        (13, 'Dört Peynirli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Dört Peynirli Pizza / Quattro Formaggi'),
        (14, 'Kremalı Mantarlı Pizza', 'Pizza', 460::numeric, NULL::integer, 'Kremalı Mantarlı Pizza / Bianca al Funghi'),
        (15, 'Kremalı Dana Füme Etli Pizza', 'Pizza', 480::numeric, NULL::integer, 'Kremalı Dana Füme Etli Pizza / Affumicata con Panna'),
        (16, 'Kasap Sucuklu Pizza', 'Pizza', 480::numeric, NULL::integer, 'Kasap Sucuklu Pizza / Turco'),
        (17, 'Kavurmalı Kasap Sucuklu Jalapenolu Pizza', 'Pizza', 510::numeric, NULL::integer, 'Kavurmalı, Kasap Sucuklu, Jalapenolu / Turkish Napolitana'),
        (18, 'Pestolu Pizza', 'Pizza', 460::numeric, NULL::integer, 'Pestolu Pizza / Pizza al Pesto'),
        (19, 'Tavuk Fümeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Tavuk Fümeli Pizza / Pizza Pollo'),
        (20, 'Dana Baconlu Pizza', 'Pizza', 480::numeric, NULL::integer, 'Dana Baconlu Pizza / Pizza al Bacon'),
        (21, 'Burratalı Pizza', 'Pizza', 580::numeric, NULL::integer, 'Burratalı Pizza / Pizza Burrata'),
        (22, 'Stracotto Makarna', 'Yemek', 330::numeric, NULL::integer, 'Stracotto Makarna / Stracotto alla Parmigiana'),
        (23, 'Sebzeli Makarna', 'Yemek', 330::numeric, NULL::integer, 'Sebzeli Makarna / Verdure Fresche'),
        (24, '5 Peynirli İtalyan Mantısı', 'Yemek', 370::numeric, NULL::integer, '5 Peynirli İtalyan Mantısı / Ravioli Formaggi'),
        (25, 'Deniz Mahsüllü Makarna', 'Yemek', 390::numeric, NULL::integer, 'Deniz Mahsüllü Makarna / Pasta Di Mare'),
        (26, 'Bolonez Soslu Makarna', 'Yemek', 350::numeric, NULL::integer, 'Bolonez Soslu Makarna / Pasta alla Bolognese'),
        (27, 'Pesto Soslu Makarna', 'Yemek', 330::numeric, NULL::integer, 'Pesto Soslu Makarna / Pesto Fresco'),
        (28, 'Körili Tavuklu Makarna', 'Yemek', 330::numeric, NULL::integer, 'Körili Tavuklu Makarna / Curry Cremoso'),
        (29, 'Kremalı Fettuccine Makarna', 'Yemek', 330::numeric, NULL::integer, 'Kremalı Fettuccine Makarna / Fettuccine Alfredo'),
        (30, 'Napoliten Soslu Makarna', 'Yemek', 320::numeric, NULL::integer, 'Napoliten Soslu Makarna / Tagliatelle alla Bolognese'),
        (31, 'Burratalı & Fıstıklı Panzarotti', 'Sandviç', 450::numeric, NULL::integer, ''),
        (32, 'Dana Baconlu Panzarotti', 'Sandviç', 420::numeric, NULL::integer, 'Dana Baconlu Panzarotti / Bacon Speciale'),
        (33, 'Hindi Fümeli Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Hindi Fümeli Panzarotti / Tacchino'),
        (34, 'Tavuk Fümeli Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Tavuk Fümeli Panzarotti / Pollo'),
        (35, 'Akdeniz Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Akdeniz Panzarottisi / Mediterraneo'),
        (36, 'Akdeniz Salatası', 'Salata', 300::numeric, NULL::integer, 'Akdeniz Salatası / Insalata Mediterranea'),
        (37, 'Burratalı Salata', 'Salata', 460::numeric, NULL::integer, 'Burratalı Salata / Burrata Rustica'),
        (38, 'Tavuk & Mevsim Meyveli Sezar Salata', 'Salata', 330::numeric, NULL::integer, ''),
        (39, 'Pesto ve Roka Salatası', 'Salata', 320::numeric, NULL::integer, 'Pesto ve Roka Salatası / Rucola al Pesto'),
        (40, 'Panna Cotta', 'Tatlı', 270::numeric, NULL::integer, 'Panna Cotta alla Vaniglia'),
        (41, 'Limon Soslu İtalyan Cheesecake', 'Tatlı', 240::numeric, NULL::integer, 'El Yapımı Limon Soslu İtalyan Cheesecake'),
        (42, 'Tiramisu', 'Tatlı', 310::numeric, NULL::integer, 'Tiramisu / Dolce Tiramisu'),
        (43, 'Americano', 'Kahve', 140::numeric, NULL::integer, ''),
        (44, 'Ice Americano', 'Kahve', 150::numeric, NULL::integer, ''),
        (45, 'Long Black', 'Kahve', 150::numeric, NULL::integer, ''),
        (46, 'Latte', 'Kahve', 160::numeric, NULL::integer, ''),
        (47, 'Ice Latte', 'Kahve', 170::numeric, NULL::integer, ''),
        (48, 'Cappuccino', 'Kahve', 170::numeric, NULL::integer, ''),
        (49, 'Macchiato', 'Kahve', 170::numeric, NULL::integer, ''),
        (50, 'Türk Kahvesi', 'Kahve', 150::numeric, NULL::integer, ''),
        (51, 'Espresso', 'Kahve', 110::numeric, NULL::integer, ''),
        (52, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (53, 'Coca-Cola', 'İçecek', 80::numeric, NULL::integer, ''),
        (54, 'Coca-Cola Zero', 'İçecek', 80::numeric, NULL::integer, ''),
        (55, 'Sprite', 'İçecek', 80::numeric, NULL::integer, ''),
        (56, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (57, 'Soğuk Çaylar', 'İçecek', 80::numeric, NULL::integer, ''),
        (58, 'Maden Suyu', 'İçecek', 50::numeric, NULL::integer, ''),
        (59, 'Su', 'İçecek', 30::numeric, NULL::integer, 'Sade Su')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT 22, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
        (1, 'Çocuk Dörtlüsü Pizza', 'Pizza', 480::numeric, NULL::integer, 'Çocuk Dörtlüsü / Kids Gusto'),
        (2, 'Akdeniz Pizza', 'Pizza', 460::numeric, NULL::integer, 'Pizza Mediterranea / Akdeniz Pizza'),
        (3, 'Peperonili Pizza', 'Pizza', 480::numeric, NULL::integer, 'Peperonili Pizza / Pizza Peperoni'),
        (4, 'MorMare Pizza', 'Pizza', 530::numeric, NULL::integer, 'MorMare Pizza / Pizza Viola'),
        (5, 'Stracciatella Pizza', 'Pizza', 530::numeric, NULL::integer, 'Pizza Stracciatella'),
        (6, 'Sebzeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Sebzeli Pizza / Pizza Verdure'),
        (7, 'Hindi Fümeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Hindi Fümeli Pizza / Pizza Tacchino'),
        (8, 'Deniz Mahsüllü Pizza', 'Pizza', 530::numeric, NULL::integer, 'Deniz Mahsüllü Pizza / Pizza Di Mare'),
        (9, 'Burratalı & Fıstıklı Pizza', 'Pizza', 630::numeric, NULL::integer, 'Burratalı & Fıstıklı Pizza / Pistacchio & Burrata'),
        (10, 'Dana Tiftikli Pizza', 'Pizza', 600::numeric, NULL::integer, 'Dana Tiftikli Pizza (Manzo) / Rustico Manzo'),
        (11, 'Kavurmalı Patlıcanlı Pizza', 'Pizza', 500::numeric, NULL::integer, 'Kavurmalı Patlıcanlı Pizza / Melanzane'),
        (12, 'Margherita Pizza', 'Pizza', 410::numeric, NULL::integer, 'Margherita Pizza / Margherita'),
        (13, 'Dört Peynirli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Dört Peynirli Pizza / Quattro Formaggi'),
        (14, 'Kremalı Mantarlı Pizza', 'Pizza', 460::numeric, NULL::integer, 'Kremalı Mantarlı Pizza / Bianca al Funghi'),
        (15, 'Kremalı Dana Füme Etli Pizza', 'Pizza', 480::numeric, NULL::integer, 'Kremalı Dana Füme Etli Pizza / Affumicata con Panna'),
        (16, 'Kasap Sucuklu Pizza', 'Pizza', 480::numeric, NULL::integer, 'Kasap Sucuklu Pizza / Turco'),
        (17, 'Kavurmalı Kasap Sucuklu Jalapenolu Pizza', 'Pizza', 510::numeric, NULL::integer, 'Kavurmalı, Kasap Sucuklu, Jalapenolu / Turkish Napolitana'),
        (18, 'Pestolu Pizza', 'Pizza', 460::numeric, NULL::integer, 'Pestolu Pizza / Pizza al Pesto'),
        (19, 'Tavuk Fümeli Pizza', 'Pizza', 460::numeric, NULL::integer, 'Tavuk Fümeli Pizza / Pizza Pollo'),
        (20, 'Dana Baconlu Pizza', 'Pizza', 480::numeric, NULL::integer, 'Dana Baconlu Pizza / Pizza al Bacon'),
        (21, 'Burratalı Pizza', 'Pizza', 580::numeric, NULL::integer, 'Burratalı Pizza / Pizza Burrata'),
        (22, 'Stracotto Makarna', 'Yemek', 330::numeric, NULL::integer, 'Stracotto Makarna / Stracotto alla Parmigiana'),
        (23, 'Sebzeli Makarna', 'Yemek', 330::numeric, NULL::integer, 'Sebzeli Makarna / Verdure Fresche'),
        (24, '5 Peynirli İtalyan Mantısı', 'Yemek', 370::numeric, NULL::integer, '5 Peynirli İtalyan Mantısı / Ravioli Formaggi'),
        (25, 'Deniz Mahsüllü Makarna', 'Yemek', 390::numeric, NULL::integer, 'Deniz Mahsüllü Makarna / Pasta Di Mare'),
        (26, 'Bolonez Soslu Makarna', 'Yemek', 350::numeric, NULL::integer, 'Bolonez Soslu Makarna / Pasta alla Bolognese'),
        (27, 'Pesto Soslu Makarna', 'Yemek', 330::numeric, NULL::integer, 'Pesto Soslu Makarna / Pesto Fresco'),
        (28, 'Körili Tavuklu Makarna', 'Yemek', 330::numeric, NULL::integer, 'Körili Tavuklu Makarna / Curry Cremoso'),
        (29, 'Kremalı Fettuccine Makarna', 'Yemek', 330::numeric, NULL::integer, 'Kremalı Fettuccine Makarna / Fettuccine Alfredo'),
        (30, 'Napoliten Soslu Makarna', 'Yemek', 320::numeric, NULL::integer, 'Napoliten Soslu Makarna / Tagliatelle alla Bolognese'),
        (31, 'Burratalı & Fıstıklı Panzarotti', 'Sandviç', 450::numeric, NULL::integer, ''),
        (32, 'Dana Baconlu Panzarotti', 'Sandviç', 420::numeric, NULL::integer, 'Dana Baconlu Panzarotti / Bacon Speciale'),
        (33, 'Hindi Fümeli Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Hindi Fümeli Panzarotti / Tacchino'),
        (34, 'Tavuk Fümeli Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Tavuk Fümeli Panzarotti / Pollo'),
        (35, 'Akdeniz Panzarotti', 'Sandviç', 400::numeric, NULL::integer, 'Akdeniz Panzarottisi / Mediterraneo'),
        (36, 'Akdeniz Salatası', 'Salata', 300::numeric, NULL::integer, 'Akdeniz Salatası / Insalata Mediterranea'),
        (37, 'Burratalı Salata', 'Salata', 460::numeric, NULL::integer, 'Burratalı Salata / Burrata Rustica'),
        (38, 'Tavuk & Mevsim Meyveli Sezar Salata', 'Salata', 330::numeric, NULL::integer, ''),
        (39, 'Pesto ve Roka Salatası', 'Salata', 320::numeric, NULL::integer, 'Pesto ve Roka Salatası / Rucola al Pesto'),
        (40, 'Panna Cotta', 'Tatlı', 270::numeric, NULL::integer, 'Panna Cotta alla Vaniglia'),
        (41, 'Limon Soslu İtalyan Cheesecake', 'Tatlı', 240::numeric, NULL::integer, 'El Yapımı Limon Soslu İtalyan Cheesecake'),
        (42, 'Tiramisu', 'Tatlı', 310::numeric, NULL::integer, 'Tiramisu / Dolce Tiramisu'),
        (43, 'Americano', 'Kahve', 140::numeric, NULL::integer, ''),
        (44, 'Ice Americano', 'Kahve', 150::numeric, NULL::integer, ''),
        (45, 'Long Black', 'Kahve', 150::numeric, NULL::integer, ''),
        (46, 'Latte', 'Kahve', 160::numeric, NULL::integer, ''),
        (47, 'Ice Latte', 'Kahve', 170::numeric, NULL::integer, ''),
        (48, 'Cappuccino', 'Kahve', 170::numeric, NULL::integer, ''),
        (49, 'Macchiato', 'Kahve', 170::numeric, NULL::integer, ''),
        (50, 'Türk Kahvesi', 'Kahve', 150::numeric, NULL::integer, ''),
        (51, 'Espresso', 'Kahve', 110::numeric, NULL::integer, ''),
        (52, 'Ayran', 'İçecek', 60::numeric, NULL::integer, ''),
        (53, 'Coca-Cola', 'İçecek', 80::numeric, NULL::integer, ''),
        (54, 'Coca-Cola Zero', 'İçecek', 80::numeric, NULL::integer, ''),
        (55, 'Sprite', 'İçecek', 80::numeric, NULL::integer, ''),
        (56, 'Fanta', 'İçecek', 80::numeric, NULL::integer, ''),
        (57, 'Soğuk Çaylar', 'İçecek', 80::numeric, NULL::integer, ''),
        (58, 'Maden Suyu', 'İçecek', 50::numeric, NULL::integer, ''),
        (59, 'Su', 'İçecek', 30::numeric, NULL::integer, 'Sade Su')
    ) AS v(sira, product_name, category, price, grams, own_name)
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = 22;
    IF n <> 59 THEN
        RAISE EXCEPTION 'Beklenen 59 kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE 'Maresta Pizza: 59 menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = 22
ORDER BY m.id;
