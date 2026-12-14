# Kullanım: python3 neon_rest.py <json girdi> <çıktı.sql>
import json, sys
d=json.load(open(sys.argv[1],encoding='utf-8'))
rid,rname,items=d['id'],d['name'],d['items']   # items: [name, category, price, grams|None, own_name|""]
names=[i[0] for i in items]
q=lambda s:"'"+s.replace("'","''")+"'"
cats=sorted({i[1] for i in items})
prods={}
for n,c,*_ in items:
    assert prods.get(n,c)==c; prods[n]=c
N=len(items)
vals=",\n".join(f"        ({k}, {q(n)}, {q(c)}, {p}::numeric, {('NULL' if g is None else int(g))}::integer, {q(o)})" for k,(n,c,p,g,o) in enumerate(items,1))
def block(): return f"""    FROM (VALUES
{vals}
    ) AS v(sira, product_name, category, price, grams, own_name)"""
sql=f"""-- =====================================================================
-- OBUMU - {rname} menüsü (restaurant_id = {rid}) -> NEON
-- Hedef: NEON (neondb, production), Esma'nın Django tabloları.
-- {N} kalem. {d.get('note','')}
-- Yeni tablo açılmaz. Eksik kategori/ürün satırları eklenir, var olanlar tekrar kullanılır.
-- Tek DO bloğu = tek transaction: hata olursa hiçbir şey kaydedilmez.
-- =====================================================================

DO $obumu$
DECLARE
    n integer;
    hatali text;
BEGIN
    -- 1) Doğru restoran mı?
    IF NOT EXISTS (SELECT 1 FROM restaurants_restaurant WHERE id = {rid} AND name = {q(rname)}) THEN
        RAISE EXCEPTION 'restaurants_restaurant id = {rid} {rname} değil. Durduruldu.';
    END IF;

    -- 2) Bu restoranın menüsü daha önce girilmiş mi?
    IF EXISTS (SELECT 1 FROM products_menuitem WHERE restaurant_id = {rid}) THEN
        RAISE EXCEPTION '{rname} için zaten menü kaydı var. Tekrar girilmedi.';
    END IF;

    -- 3) Aynı adlı ürün başka kategoride varsa durdur (yanlış ürüne bağlanmasın)
    SELECT string_agg(p.name || ' (Neon: ' || c.name || ', yeni: ' || v.category || ')', '; ') INTO hatali
{block()}
    JOIN products_product p  ON p.name = v.product_name
    JOIN products_category c ON c.id = p.category_id
    WHERE c.name <> v.category;
    IF hatali IS NOT NULL THEN
        RAISE EXCEPTION 'Kategori uyuşmazlığı: %', hatali;
    END IF;

    -- 4) Eksik kategoriler
    INSERT INTO products_category (name)
    SELECT DISTINCT v.category
{block()}
    ON CONFLICT (name) DO NOTHING;

    -- 5) Eksik ürünler (var olanlar tekrar kullanılır)
    INSERT INTO products_product (name, category_id)
    SELECT DISTINCT v.product_name, c.id
{block()}
    JOIN products_category c ON c.name = v.category
    ON CONFLICT (name) DO NOTHING;

    -- 6) Menü kayıtları
    INSERT INTO products_menuitem
        (restaurant_id, product_id, name, description, price, grams, image, is_available, created_at, updated_at)
    SELECT {rid}, p.id, v.own_name, NULL, v.price, v.grams, NULL, TRUE, now(), now()
{block()}
    JOIN products_product p ON p.name = v.product_name
    ORDER BY v.sira;

    -- 7) Kontrol
    SELECT COUNT(*) INTO n FROM products_menuitem WHERE restaurant_id = {rid};
    IF n <> {N} THEN
        RAISE EXCEPTION 'Beklenen {N} kayıt, eklenen %. Geri alındı.', n;
    END IF;

    RAISE NOTICE '{rname}: {N} menü kaydı eklendi.';
END
$obumu$;

-- 8) Doğrulama (yalnızca okuma)
SELECT p.name AS urun, c.name AS kategori, m.price AS fiyat, m.grams AS gramaj
FROM products_menuitem m
JOIN products_product p  ON p.id = m.product_id
JOIN products_category c ON c.id = p.category_id
WHERE m.restaurant_id = {rid}
ORDER BY m.id;
"""
open(sys.argv[2],'w',encoding='utf-8').write(sql); print(N, cats)
