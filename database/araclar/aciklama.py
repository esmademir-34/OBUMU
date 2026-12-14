import re,json,glob
s=open('../neon/01_Neon_Menu_Aktarimi.sql',encoding='utf-8').read()
names={int(i):n for i,n in re.findall(r"^\s+\((\d+), '([^']*)'\),?$",s,re.M)}
for f in glob.glob('menuler/r*.json'):
    j=json.load(open(f)); names[j['id']]=j['name']
D={
1:"Et ve tavuk tantuni çeşitleri ile tavuk döner, Antakya döner ve servis döner.",
2:"Izgara et, ciğer, kebap ve tavuk servis/dürüm; et ve tavuk tantuni; paça ve mercimek çorbası.",
3:"Et ve tavuk döner ağırlıklı menü: Antakya, Bazuka ve Zurna döner, iskender, sarma beyti ve tantuni çeşitleri.",
4:"Et ve tavuk burger çeşitleri; burgerler farklı gramaj seçenekleriyle sunuluyor, mini burger menüleri de var.",
5:"Et ve tavuk tantuni (somun, lavaş, açık, yoğurtlu) ile mercimek ve paça çorbası.",
6:"Kahvaltı, makarna, çorba, pasta ve tatlı çeşitleri ile geniş kahve ve içecek menüsü sunan kafe.",
7:"Et ve tavuk tantuni çeşitleri, tavuk döner ve pilav üstü seçenekler.",
8:"Tavuk ve et döner, Antakya, Bazuka ve Zurna döner ile et ve tavuk tantuni.",
9:"Türk kahvesi, espresso bazlı ve soğuk kahveler, geniş içecek menüsü; tost, gözleme ve atıştırmalıklar.",
10:"Ciğer, Adana kebap, kuşbaşı ve tavuk şiş servis/dürüm; paça ve mercimek çorbası, mumbar.",
11:"Kebap, kaburga ve büryan; ızgara çeşitleri, dürümler, güveç, sac kavurma ve tantuni.",
12:"Kokoreç çeşitleri, midye, mumbar, şırdan, köfte ve sucuk.",
13:"Adana kebap, ciğer, kuşbaşı ve tavuk şiş servis ile dürüm çeşitleri.",
14:"Paça, işkembe, mercimek ve tavuk çorbası; kavurma, et haşlama, sulu yemek ve döner çeşitleri.",
15:"Antakya ve Zurna döner, tavuk döner porsiyon, pilav üstü döner ve vejetaryen dürüm.",
16:"Tavuk ve et döner çeşitleri, Maytako, Mayburrito, döner burger ve pide; paylaşımlık menüler, tatlı ve dondurma.",
17:"Tavuk döner, rokalı sarımsaklı döner dürüm, pilav üstü döner ile et ve tavuk tantuni.",
18:"Et ve tavuk kavurma; porsiyon ve dürüm olarak.",
19:"Et tantuni ile tavuk döner ve pilav üstü tavuk döner.",
20:"Et ve tavuk tantuni, Antakya, Bazuka ve Zurna döner, iskender, patso ve ayranlı menüler.",
22:"İtalyan mutfağı: pizza, makarna, salata ve sandviç çeşitleri; tatlı ve kahve.",
23:"Et ve tavuk döner ile tantuni (pide, çift pide, lavaş, somun), iskender, köfte ve pilav üstü seçenekler.",
24:"Et ve tavuk tantuni, tavuk döner, pilav üstü döner, çorba çeşitleri ve kuru fasulye pilav.",
25:"Kıyma, ciğer, kuşbaşı, kaburga, tavuk şiş ve kanat; porsiyon ve dürüm, farklı gramaj seçenekleriyle.",
26:"Tavuk döner, pilav üstü döner ile et ve tavuk tantuni.",
27:"Atom, avokado, muzlu süt ve meyve suları; gözleme, börek, tost ve sıkma.",
28:"Lahmacun (klasik, Urfa ve Antep usulü) ve pide çeşitleri.",
29:"Kilo tavuk ve tavuk çeşitleri (kanat, incik, külbastı, tavuk köfte); geniş meze ve salata seçenekleri.",
30:"Sulu yemek, ızgara (Adana kebap, tavuk şiş), et kavurma, Kilis tava, tas kebabı, lahmacun ve çorba.",
31:"Et ve tavuk tantuni, döner dürüm ve servis, mercimek ve paça çorbası.",
32:"Çiğ köfte porsiyon ve dürüm çeşitleri (farklı gramajlarda), ayran ve şalgam seçenekleri.",
33:"Sulu yemek, ızgara (kebap, ciğer şiş, kuşbaşı, tavuk şiş), kilo tavuk ve çorba çeşitleri.",
34:"Ev yemekleri ve sulu yemekler, ızgara, pide, lahmacun, çorba ve sütlaç.",
35:"Et ve tavuk tantuni çeşitleri (somun, açık, yoğurtlu).",
}
assert len(D)==34 and set(D)<=set(names)
q=lambda x:"'"+x.replace("'","''")+"'"
rows=",\n".join(f"        ({i}, {q(names[i])}, {q(D[i])})" for i in sorted(D))
open('Restoran_Aciklamalari_Neon.sql','w',encoding='utf-8').write(f"""-- =====================================================================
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
{rows}
    ) AS v(id, name, aciklama) ON r.id = v.id AND r.name = v.name;
    IF n <> 34 THEN
        RAISE EXCEPTION 'Numara/ad eşleşmesi 34 değil, % çıktı. Hiçbir şey değişmedi.', n;
    END IF;

    -- 2) Dolu açıklamanın üzerine yazılmaz: sadece boş olanlar sayılır ve güncellenir
    SELECT COUNT(*) INTO bos
    FROM restaurants_restaurant
    WHERE id IN ({", ".join(str(i) for i in sorted(D))})
      AND (description IS NULL OR description = '');

    -- 3) Güncelleme
    UPDATE restaurants_restaurant r
    SET description = v.aciklama,
        updated_at  = now()
    FROM (VALUES
{rows}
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
""")
for i in sorted(D): print(f"| {i} | {names[i]} | {D[i]} |")
