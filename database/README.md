# OBUMU – Veritabanı SQL dosyaları (Açelya)

Bu klasörde restoran menülerini ve fiyatlarını veritabanına girmek için yazılan
SQL dosyaları ve bu dosyaları üreten küçük Python araçları var.
Hazırlanma tarihi: 13–14 Aralık 2026.

> **Uyarı:** Bu dosyaların hepsi **zaten çalıştırıldı.** Yeniden çalıştırmak gerekmez.
> Menü dosyalarında güvenlik kontrolü var: restoranın menüsü zaten girilmişse dosya
> hiçbir şey eklemeden durur. Yine de tekrar çalıştırmayın.
>
> Menü ve fiyat değişikliklerini artık **yönetici panelinden** (`/admin/`) yapın.
> SQL ile menü değiştirilirse `average_price` güncellenmez. Değişiklikten sonra
> `python manage.py recalculate_restaurant_stats --apply` çalıştırılmalı
> (bkz. [backend/README.md](../backend/README.md)).

Dosyalarda şifre ya da bağlantı adresi yok.

## Klasörler

| Klasör | İçerik | Nerede çalıştı |
|---|---|---|
| `yerel/` | İlk 8 restoranın menüsü, eski yerel tablolara (`products`, `restaurant_products`) | Yerel PostgreSQL (`obumu`) |
| `neon/01_Neon_Menu_Aktarimi.sql` | Yereldeki 11 restoranın menüsünün Django tablolarına toplu aktarımı (17 yemek türü, 312 çeşit, 421 menü kaydı) | Neon |
| `neon/restoranlar/` | Kalan 23 restoranın menüsü, doğrudan Django tablolarına (`products_category`, `products_product`, `products_menuitem`) | Neon |
| `neon/duzeltmeler/` | Kola birleştirme, aynı ürünlerin birleştirilmesi, Kırmızı Tantuni saat düzeltmeleri | Neon |
| `neon/Restoran_Aciklamalari_Neon_CALISTIRILMADI.sql` | 34 restoran için menüden yazılmış açıklama taslakları. **Çalıştırılmadı**: açıklamaları işletmeler kendileri girecek | — |
| `yedekler/` | Neon menü tablolarının ve eski yerel tabloların yedekleri (aşağıya bak) | — |
| `araclar/` | SQL dosyalarını üreten Python betikleri ve restoran menülerinin JSON hâli (`menuler/r<id>.json`) | — |

## Neon'da çalıştırılma sırası

1. `neon/01_Neon_Menu_Aktarimi.sql`: 11 restoran, 421 kayıt
2. `neon/restoranlar/*.sql`: her restoran tek tek (23 dosya)
3. `neon/duzeltmeler/01_Kola_Birlestirme_Neon.sql`: Kutu/Şişe Kola ve Coca-Cola → "Kola" (10 kayıt taşındı)
4. `neon/duzeltmeler/02_Urun_Birlestirme_Neon.sql`: Şalgam Suyu → Şalgam, Şişe Su → Su vb. (10 kayıt taşındı)
5. `neon/duzeltmeler/03_…` ve `04_…`: Kırmızı Tantuni'nin saatinden "teyit bekliyor" silindi, saat "Her gün 09:00 - 00:00" yapıldı

Sonuç: **34 aktif restoranda 964 menü kaydı.**

Bu klasörde dosyası olmayan, sohbette elle çalıştırılmış bir komut daha var:
#21 Paşaoğlu Döner'in `restaurants_restaurant.is_active` değeri `false` yapıldı.
İşletme dükkân değiştiriyor, yeni yerine geçince menüsü girilip tekrar `true` yapılacak.

## Veri kuralları (Esma'nın şemasına göre)

- `id` sütunlarına değer yazılmaz. Her satırda `created_at = now()`, `updated_at = now()`, `is_available = true` yazılır.
- Gramajı bilinmeyen üründe `grams = NULL` (sitede "Gramaj belirtilmemiş" görünür). Gramaj tahmin edilmedi.
- Aynı yemek birden çok restoranda **aynı çeşit adıyla** (`products_product.name`) girildi, böylece fiyat karşılaştırması çalışıyor.
  Restoranın menüdeki kendi adı farklıysa `products_menuitem.name` alanında duruyor.
- Boyut/gramaj farkı olan ürünler (ör. Rozzo 100/150/200 g) aynı çeşit, farklı `grams` ile girildi.
- Kola: kutu, şişe ve Coca-Cola → "Kola". 1 L / 2,5 L kola, Coca-Cola Zero ve Pepsi ürünleri ayrı çeşit.
- Fiyatı menüde "—" olan ürünler, otomatik masa ücreti, soslar ve "farkla" yazan ek ücretler girilmedi.
- Esma'nın şemasında et türü (`meat_type`) olmadığı için bu bilgi aktarılmadı.
- Hiçbir dosya yeni tablo veya geçici tablo açmaz, silme yapmaz (`DROP` / `DELETE` / `TRUNCATE` yok).
- Neon dosyaları tek bir `DO` bloğu, yani tek bir işlemdir: kontrollerden biri tutmazsa hiçbir şey kaydedilmez.

## Araçlar

```bash
cd database/araclar
python3 neon_rest.py menuler/r2.json Cigerci_Ramazan_Neon.sql     # tek restoran için SQL üretir
python3 summ.py                                                   # restoranların menü özetini yazdırır
python3 aciklama.py                                               # açıklama taslağı SQL'ini üretir
```

`build_neon.py`, yerel veritabanından alınan `menu_export.csv` dosyasından
`01_Neon_Menu_Aktarimi.sql` dosyasını üretir. CSV dosyası depoya eklenmedi.

## Bilinen açık noktalar

- Poyraz Lokantası'nın içecekleri menüde yoktu, girilmedi.
- Chef Kebap'ın fotoğrafta okunamayan içecekleri (Coca Cola, Fanta, Ayran ve Soda dışındakiler) girilmedi.
- Şu çiftler aynı ürün mü, bilinmediği için birleştirilmedi: Kebap / Adana Kebap, Tavuk Servis–Dürüm / Tavuk Şiş,
  Sütlaç / Fırın Sütlaç, Servis Döner / Döner Servis. (Kaz Başı ile Kazbaşı farklı ürünler.)
- `menu_export.csv` depoya eklenmedi (içindeki 421 kaydın hepsi `01_Neon_Menu_Aktarimi.sql` içinde).

## Yedekler

`yedekler/neon_menuler_14_12_2026.backup`: Neon'daki `products_category`, `products_product` ve
`products_menuitem` tablolarının `pg_dump` yedeği (14.12.2026, özel biçim, pg_dump 19 ile alındı).
**Ürün birleştirmesinden (`02_Urun_Birlestirme_Neon.sql`) önce alındı**; menü kaydı sayısı aynı (964).
İçinde şifre yok. Gerekirse açmak için: `pg_restore --list neon_menuler_14_12_2026.backup`.

`yedekler/urunler_yerel_yedek_14_12_2026.backup`: Açelya'nın yerel veritabanındaki (`obumu`) eski
`products` ve `restaurant_products` tablolarının `pg_dump` yedeği (14.12.2026, pg_dump 19). Site bu
tabloları kullanmıyor; sadece arşiv amaçlı.

İkisinde de şifre yok. Canlı veritabanına geri yüklemeden önce mutlaka Esma'ya danışın.
