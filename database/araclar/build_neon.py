import csv, sys
rows=list(csv.DictReader(open(sys.argv[1],encoding='utf-8-sig')))
assert len(rows)==421
# Neon'a özel ad eşlemeleri: (eski_ad, kategori) -> yeni ürün adı ; menuitem.name restoranın kendi adını korur
RENAME={('Atom','Spesiyal'):'Atom (Sokak Spesiyal)',
        ('Et Tantuni Yoğurtlu','Tantuni'):'Yoğurtlu Et Tantuni',
        ('Et Döner Pilav Üstü','Döner'):'Pilav Üstü Et Döner'}
KEEP_OWN_NAME={('Et Tantuni Yoğurtlu','Tantuni'),('Et Döner Pilav Üstü','Döner')}
q=lambda s:"'"+s.replace("'","''")+"'"
products={}
items=[]
rest={}
for r in rows:
    key=(r['urun'],r['kategori'])
    pname=RENAME.get(key,r['urun'])
    if pname in products: assert products[pname]==r['kategori'],(pname,products[pname],r['kategori'])
    products[pname]=r['kategori']
    own=r['urun'] if key in KEEP_OWN_NAME else ''
    g='NULL' if r['weight_grams']=='NULL' else str(int(r['weight_grams']))
    items.append((int(r['restaurant_id']),pname,own,g,r['price']))
    rest[int(r['restaurant_id'])]=r['restoran']
cats=sorted(set(products.values()))
NP,NC,NI,NR=len(products),len(cats),len(items),len(rest)
out=[]
w=out.append
w(f"""-- =====================================================================
-- OBUMU - Yerel menü verilerini Esma'nın Django tablolarına aktarma (NEON)
-- Hedef: NEON (neondb, production). Yerel veritabanında ÇALIŞTIRMAYIN.
-- Kaynak: yerel products + restaurant_products dışa aktarımı (menu_export.csv, 13.12.2026)
-- Yazılan tablolar: products_category ({NC}), products_product ({NP}), products_menuitem ({NI})
-- Yeni tablo AÇILMAZ, geçici tablo da kullanılmaz. id sütunlarına değer yazılmaz.
-- Tamamı tek DO bloğu = tek transaction: herhangi bir hata olursa hiçbir şey kaydedilmez.
--
-- Neon'a özel ad düzeltmeleri (yerel veritabanı değişmez):
--   * Sokak Cafe 'Atom' (Spesiyal) -> ürün adı 'Atom (Sokak Spesiyal)' (Kilo Tavuk'taki Atom mezesiyle çakışmasın)
--   * Hatipoğlu 'Et Tantuni Yoğurtlu' -> ürün 'Yoğurtlu Et Tantuni'  (menuitem.name = 'Et Tantuni Yoğurtlu')
--   * Hatipoğlu 'Et Döner Pilav Üstü' -> ürün 'Pilav Üstü Et Döner'  (menuitem.name = 'Et Döner Pilav Üstü')
-- Gramajı olmayanlarda grams = NULL (sitede "Gramaj belirtilmemiş" görünür).
-- Not: Esma'nın şemasında et türü (meat_type) sütunu olmadığı için bu bilgi aktarılmaz.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
BEGIN
    -- 1) Güvenlik: Esma'nın tabloları boş olmalı (iki kez çalıştırılırsa durur)
    IF EXISTS (SELECT 1 FROM products_category)
       OR EXISTS (SELECT 1 FROM products_product)
       OR EXISTS (SELECT 1 FROM products_menuitem) THEN
        RAISE EXCEPTION 'Ürün tabloları boş değil. Aktarım durduruldu, hiçbir şey eklenmedi.';
    END IF;

    -- 2) Güvenlik: {NR} restoran Neon'da aynı numara ve aynı adla olmalı
    SELECT COUNT(*) INTO n
    FROM restaurants_restaurant r
    JOIN (VALUES
""")
w(",\n".join(f"        ({i}, {q(nm)})" for i,nm in sorted(rest.items())))
w(f"""
    ) AS v(id, name) ON r.id = v.id AND r.name = v.name;
    IF n <> {NR} THEN
        RAISE EXCEPTION 'restaurants_restaurant tablosunda numara/ad eşleşmesi {NR} değil, % çıktı. Aktarım durduruldu.', n;
    END IF;

    -- 3) Kategoriler ({NC})
    INSERT INTO products_category (name)
    SELECT v.name FROM (VALUES
""")
w(",\n".join(f"        ({q(c)})" for c in cats))
w(f"""
    ) AS v(name);

    -- 4) Ürünler / çeşitler ({NP})
    INSERT INTO products_product (name, category_id)
    SELECT v.name, c.id
    FROM (VALUES
""")
w(",\n".join(f"        ({q(p)}, {q(c)})" for p,c in sorted(products.items(), key=lambda x:(x[1],x[0]))))
w(f"""
    ) AS v(name, category)
    JOIN products_category c ON c.name = v.category;

    SELECT COUNT(*) INTO n FROM products_product;
    IF n <> {NP} THEN
        RAISE EXCEPTION 'Beklenen {NP} ürün, eklenen %. Aktarım geri alındı.', n;
    END IF;

    -- 5) Restoran menüleri ({NI})
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT v.restaurant_id, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
    FROM (VALUES
""")
w(",\n".join(f"        ({rid}, {q(p)}, {q(o)}, {pr}::numeric, {g}::integer)" for rid,p,o,g,pr in items))
w(f"""
    ) AS v(restaurant_id, product_name, own_name, price, grams)
    JOIN products_product p ON p.name = v.product_name;

    SELECT COUNT(*) INTO n FROM products_menuitem;
    IF n <> {NI} THEN
        RAISE EXCEPTION 'Beklenen {NI} menü kaydı, eklenen %. Aktarım geri alındı.', n;
    END IF;

    RAISE NOTICE 'Aktarım tamam: {NC} kategori, {NP} ürün, {NI} menü kaydı.';
END
$obumu$;

-- 6) Doğrulama (yalnızca okuma)
SELECT
    (SELECT COUNT(*) FROM products_category) AS kategori,
    (SELECT COUNT(*) FROM products_product)  AS urun,
    (SELECT COUNT(*) FROM products_menuitem) AS menu_kaydi;
""")
open(sys.argv[2],'w',encoding='utf-8').write("".join(out))
print(NC,NP,NI,NR)
