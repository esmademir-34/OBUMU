# OBUMU Backend

Erdemli (Mersin) restoran rehberi için Django 6.1 + Django REST Framework API'si.
Veritabanı: `.env` içinde `DATABASE_URL` varsa **Neon/PostgreSQL** (proje: `my-neon-project`,
kimlik `misty-cherry-32848765`), yoksa yerel **SQLite**. Testler her zaman SQLite kullanır.
Django kendi tablolarını (`restaurants_restaurant`, `products_*`, `auth_user`…) yönetir;
Açelya'nın SQL ile kurduğu ilk tablolar (`restaurants`, `menu_items`…) olduğu gibi duruyor.

## Kurulum

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cd OBUMU
cp .env.example .env                 # değerleri doldur (".env" repoya eklenmez)
python manage.py migrate
python manage.py runserver
```

## Test

```bash
cd OBUMU
python manage.py test                # tüm testler
python manage.py test users          # yalnızca kullanıcı modülü
python manage.py test restaurants    # yalnızca restoran modülü
python manage.py makemigrations --check --dry-run   # model/migration uyumu
```

## Ortam değişkenleri

Bkz. `OBUMU/.env.example`. Önemliler: `DJANGO_SECRET_KEY` (üretimde zorunlu),
`DJANGO_DEBUG` (üretimde `False`), `EMAIL_VERIFICATION_BASE_URL`, SMTP ayarları.
`DJANGO_DEBUG=False` iken `DJANGO_SECRET_KEY` yoksa uygulama bilerek açılmaz.

> Eski ZIP'teki `SECRET_KEY` dosyadan dışarı çıkmış kabul edilmelidir; yenisini üret.

### E-posta (doğrulama e-postaları)

`.env`'de `EMAIL_HOST_USER` ve `EMAIL_HOST_PASSWORD` doluysa e-postalar gerçekten gönderilir
(varsayılan Gmail: `smtp.gmail.com:587`, TLS). İkisi boşsa e-postalar terminale yazdırılır.

Gmail için: ekibin ortak Gmail hesabında **2 Adımlı Doğrulama**'yı aç → Google hesabı →
Güvenlik → **Uygulama şifreleri** → 16 harflik şifreyi `EMAIL_HOST_PASSWORD`'e yaz (normal
Gmail şifresi çalışmaz). Gmail günde ~500 e-posta gönderir; büyürseniz Brevo/Mailgun gibi
bir sağlayıcıya geçilir (yalnızca `.env` değişir). Deneme:

```bash
python manage.py send_test_email kendi-adresin@ornek.com
```

`EMAIL_VERIFICATION_BASE_URL`: e-postadaki bağlantının başı. Site yayına alınınca gerçek
adres yazılmalı (yoksa bağlantı `127.0.0.1` gösterir ve başka bilgisayarda açılmaz).

## API

Varsayılan izin **IsAuthenticated**'dır; herkese açık uçlar `permission_classes` ile
açıkça belirtilmiştir. Kimlik doğrulama: `Authorization: Token <token>`.

### Kullanıcı — `/api/users/`

| HTTP | Yol | Açıklama |
|---|---|---|
| POST | `register/` | `username, email, password, phone` zorunlu; `first_name, last_name` isteğe bağlı. `accept_terms: true` KVKK onay kutusu (metinler yayındaysa zorunlu, aşağıya bak). Hesap pasif açılır, doğrulama e-postası gider. Yanıt: `201` + `username, email, first_name, last_name` (parola/telefon dönmez). E-posta gönderilemezse `503` ve kayıt geri alınır. |
| GET | `verify/<uidb64>/<token>/` | E-posta doğrulama. |
| POST | `resend-verification/` | `email` → doğrulanmamış hesaba yeni bağlantı gönderir. E-posta kayıtlı olsun olmasın yanıt aynıdır (`200`); saatte 5 istek. Yöneticinin kapattığı hesaba bağlantı gitmez. Gönderilemezse `503`. |
| POST | `login/` | `email, password` → `{message, token, user}`. Yanlış bilgi `401`, doğrulanmamış hesap `403`. Yöneticinin kapattığı hesap da `403` döner, yanıtta `"code": "account_closed"` bulunur: doğrulama mesajı yerine `error` metnini göster. |
| GET/PATCH | `profile/` | `first_name, last_name, phone, profile_photo` (multipart). `profile_photo: null` fotoğrafı kaldırır. Yanıtta ayrıca `terms: {current_version, accepted_version, needs_acceptance}`. |
| POST | `change-password/` | `old_password, new_password`; eski token iptal edilir. |
| POST | `logout/` | Token'ı siler. |
| POST | `accept-terms/` | `{accept_terms: true}` → güncel metin sürümünü onaylar; yanıt `{terms}`. Metin yayında değilse `400`. |
| POST | `delete-account/` | `{password}` → hesabı ve kişisel verileri **kalıcı** siler (aşağıya bak). Yanlış şifre `400 {"password": [...]}`, yönetici hesabı `403`. |
| GET | `my-data/` | "Verilerimi indir": kullanıcı hakkında tutulan her şey tek JSON dosyası (`obumu-verilerim.json`). |
| GET | `profiles/<username>/` | Başka bir üyenin profili (giriş ister): `username, first_name, last_name, profile_photo, date_joined, total_reviews, average_score_given, is_me`. E-posta, telefon ve favoriler **asla** dönmez. Pasif/olmayan kullanıcı `404`. |
| GET | `profiles/<username>/reviews/` | O üyenin yorumları ve puanları, en yeni önce (yorum formatı aşağıda; sayfalı). |

Telefon: boşluk/tire/parantez atılır (`0555 111 22 33` → `05551112233`); en az 10 rakam,
isteğe bağlı baştaki `+`, en fazla 15 karakter.
`register` ve `login` oran sınırlıdır (varsayılan 10/dk ve 10/saat; aşılırsa `429`).

**KVKK.**
- *Metin onayı:* Render'da `LEGAL_TERMS_VERSION` (ör. `1.0`) ayarlanınca üyelikte `accept_terms: true`
  zorunlu olur (yoksa `400 {"accept_terms": [...]}`) ve kim, hangi sürümü, ne zaman onayladı
  kaydedilir (`/admin/` → *Metin onayları*, değiştirilemez). Boşken (metinler yayında değilken)
  onay istenmez. Metin değişince sürüm artırılır; `profile/` → `terms.needs_acceptance: true`
  olan kullanıcıya site yeniden onay ekranı gösterir ve `accept-terms/` çağırır.
- *Hesap silme* (`delete-account/`): hesap, profil ve fotoğrafı, yorumlar ve fotoğrafları
  (restoran puanları yeniden hesaplanır), favoriler, yorum şikâyetleri, işletme başvuruları ve
  yetkileri, metin onayları silinir. Sorun bildirimleri ve tıklamalar kişiden ayrılır
  (bildirimdeki e-posta da silinir); işlem kayıtlarında kullanıcı adı "Silinmiş kullanıcı" olur. Yöneticiler kendini buradan silemez. Geri alınamaz.
- *Verilerimi indir* (`my-data/`): `account, consents, reviews, favorites, review_reports,
  business_applications, managed_restaurants, feedback, restaurant_clicks, exported_at`.

### Restoran — `/api/restaurants/` (salt okunur)

Erişim (ekip kararı, 22.12.2026 — Google da görebilsin): restoranları, menüleri, fiyatları ve
yorumları **okumak herkese açık**. Yorum yazmak/düzenlemek, favori ve şikâyet **giriş ister**
(girişsiz `401`). Girişsiz ziyaretçi yorumcuların soyadının yalnızca baş harfini görür (`Y.`).

| Yol | Giriş | Açıklama |
|---|---|---|
| `GET /` | — | Sayfalı liste (`count, next, previous, results`). |
| `GET /nearby/?lat=&lon=[&radius=]` | — | Konuma göre en yakından uzağa. `radius` **kilometre**; verilmezse sınır yok. |
| `GET /<id>/` | — | Detay. Pasif restoran `404`. |
| `GET /<id>/menu/[?category=&min_grams=]` | — | Restoranın menüsü (yemek türü ve ada göre, Türk alfabesiyle sıralı; **Kahve ve İçecek en sonda**). |
| `GET /<id>/reviews/` | — | Yorumlar, en yeni önce; sayfalı (10'ar, `page_size` en çok 50). |
| `POST /<id>/reviews/` | ✔ | Yorum yaz (aşağıya bak). |
| `GET /<id>/ratings/` | — | Genel puan + 5 kategorinin ayrı ortalaması. |
| `PUT /<id>/favorite/` | ✔ | Favorilere ekle (`201`; zaten favoriyse `200`). |
| `DELETE /<id>/favorite/` | ✔ | Favorilerden çıkar (`200`; zaten değilse de `200`). |

Her restoran kaydında ayrıca `favorites_count` (kaç kişi favoriledi; herkese açık sayı) ve
`is_favorite` (giriş yapan kullanıcının favorisi mi; girişsizse `false`) bulunur.
Favori ekle/çıkar yanıtı: `{restaurant, is_favorite, favorites_count}`.

**Favori listem** — `GET /api/favorites/` (giriş ister): yalnızca giriş yapan kullanıcının
favori restoranları, en son eklenen önce, restoran listesiyle aynı formatta ve sayfalı.
Başka birinin favorilerini görmenin bir yolu yoktur (madde 2 ve 7).

Liste parametreleri (hepsi birlikte kullanılabilir): `search` (ad, açıklama, adres;
Türkçe karakterden/büyük-küçük harften bağımsız, çok kelimede hepsi aranır), `district`, `city`,
`has_delivery=true|false`, `min_rating=0..5`, `is_open=true|false`, `lat`+`lon`(+`radius`),
`ordering`, `page`, `page_size` (en çok 100).
Geçersiz parametre `400` döner (sessizce yok sayılmaz). `latitude, longitude, average_rating,
average_price` JSON'da **sayı**dır. Konum verildiğinde her kayıtta `distance_km` bulunur.

**Filtre → parametre eşlemesi (madde 3):**

| Ekrandaki filtre | Parametre |
|---|---|
| Yakınımdaki | `lat`, `lon` (+ `radius` km) — konum izni yoksa gönderme; diğerleri çalışır |
| Popüler | `ordering=popular` — en çok yorum, eşitse en çok favori, eşitse en çok tıklama |
| En yüksek puanlı | `ordering=-average_rating` (+ istersen `min_rating`) |
| En uygun fiyatlı | `ordering=average_price` — menü ortalaması, menüsü olmayanlar sona |
| Paket servis | `has_delivery=true` |
| Şu anda açık | `is_open=true` |

`ordering` değerleri: `name, average_rating, total_reviews, created_at, average_price`
(başına `-` ile ters), `popular`, konum varsa `distance` (konum verilince varsayılan).
**Hiç `ordering` yoksa:** karışık sıra — her gün değişir, gün içinde sabittir (sayfalama bozulmaz).

**Restoran kartı için alanlar (herkese açık liste):** `id, name, district, average_rating,
total_reviews, starting_price, cover_image, is_open, has_delivery` (+ `is_sponsored`).
`starting_price`: satıştaki en ucuz menü ürününün fiyatı ("…₺'den başlayan"); menü yoksa
`null` (kartta fiyat gösterme). `cover_image` fotoğraf yoksa `null`. Detay (`/<id>/`)
aynı alanlara ek olarak `latitude, longitude` (harita), telefon, adres, saatleri ve
**galeriyi** verir: `photos: [{id, image, caption}]` (sıralı; galeri yoksa `[]`).

**Her restoran kaydında ayrıca:** `favorites_count`, `is_favorite`, `click_count`,
`is_open` (`true` / `false` / saat girilmemişse `null`) ve `hours`:
`[{weekday: 0-6 (0 = Pazartesi), weekday_name, opens: "09:00", closes: "22:00"}]`.
`average_price` menüdeki satıştaki ürünlerin ortalamasıdır (otomatik; menü yoksa `null`).

**Çalışma saati kuralları:** kapanış açılıştan önceyse gece yarısını geçer (`17:00–04:00`
ertesi sabah 04:00'e kadar açık); açılış = kapanış ise 24 saat; kaydı olmayan gün kapalı.
Hiç saat girilmemiş restoranın durumu bilinmez (`is_open: null`) ve `is_open` filtresinin
ne `true` ne `false` sonucunda çıkar. Saat Türkiye saatine göre hesaplanır. Saatler yönetici
panelinde restoran sayfasından ya da işletme panelinden düzenlenir.

**Öne Çıkanlar — `GET /api/restaurants/featured/` (giriş gerekmez, madde 11):**
`{label: "Sponsorlu", results: [restoran, ...]}` — aktif sponsorlu işletmeler, sıra her gün
karışır. Her restoran kaydında (listede, detayda, favorilerde) `is_sponsored` vardır; `true`
ise kartta **"Sponsorlu" etiketi** gösterilmeli. Sponsorluk puanı ve normal listedeki
sıralamayı **etkilemez**; sponsor olmayanlar normal listede görünmeye devam eder.

### Yorum ve puan — `/api/restaurants/<id>/reviews/`, `/api/reviews/<id>/` (okumak herkese açık; yazmak giriş ister)

Her yorumda 5 kategori, her biri **1–5** (hepsi zorunlu):
`score_overall` (genel memnuniyet), `score_taste` (lezzet), `score_value` (fiyat performansı),
`score_service` (hizmet), `score_cleanliness` (temizlik). `comment` zorunlu, en çok 2000 karakter.

**Yazma** — `POST /api/restaurants/<id>/reviews/`: JSON ya da fotoğraflıysa `multipart/form-data`;
fotoğraflar `photos` adıyla (aynı adla birden çok dosya), yorum başına **en fazla 5**, her biri
en çok 5 MB (`REVIEW_PHOTO_MAX_BYTES`). Aynı kullanıcı aynı restorana birden çok yorum yazabilir.

**Düzenleme** — `PATCH /api/reviews/<id>/`: yalnızca yorumun sahibi (başkası `403`).
Değişen alanları gönder; yeni fotoğraf `photos`, silinecek fotoğraflar `remove_photo_ids`
(fotoğraf `id` listesi). Toplam yine en fazla 5. **Silme** — `DELETE /api/reviews/<id>/` (sahibi; `204`).
`PUT` yok (`405`).

Yorum yanıtı:
```json
{
  "id": 7,
  "restaurant": {"id": 3, "name": "Katık Döner"},
  "user": {"username": "ayse", "first_name": "Ayşe", "last_name": "", "profile_photo": null},
  "comment": "Çok iyi",
  "score_overall": 5, "score_taste": 4, "score_value": 3, "score_service": 4, "score_cleanliness": 5,
  "average_score": 4.2,
  "photos": [{"id": 12, "image": "http://127.0.0.1:8000/media/review_photos/a.png"}],
  "is_mine": true,
  "created_at": "...", "updated_at": "..."
}
```
Yorumcunun e-posta/telefonu asla dönmez. `is_mine` düzenle/sil düğmelerini göstermek için.

**Restoran puanı otomatik:** her yorum eklenince/düzenlenince/silinince restoranın
`average_rating`'i (yorumların 5 kategori ortalamalarının ortalaması, 2 ondalık) ve
`total_reviews`'i yeniden hesaplanır — yönetici panelinden yapılan silmeler dahil.
Böylece listedeki `min_rating` filtresi ve `ordering=-average_rating` gerçek puanla çalışır.

`GET /api/restaurants/<id>/ratings/` yanıtı: `{restaurant, average_rating, total_reviews,
categories: [{key, label, average}]}` — yorum yoksa kategori ortalamaları `null`.

Şikâyet/moderasyon (madde 6) 4. aşamada eklenecek.

### Ürün ve fiyat karşılaştırma — `/api/products/` (herkese açık)

Yapı: **yemek türü** (`Döner`) → **ürün çeşidi** (`Tavuk Döner`, `Et Döner`) →
**menü ürünü** (bir restoranda o çeşit: fiyat, gramaj). Karşılaştırma çeşit üzerinden yapılır.

| Yol | Açıklama |
|---|---|
| `GET /categories/?in_menu=1` | Yemek türleri ve çeşitleri: `[{id, name, products: [{id, name}]}]`. `in_menu=1` ile yalnızca en az bir aktif restoranda satışta olan çeşitler gelir; çeşidi kalmayan tür gizlenir (karşılaştırma sayfası için önerilir). |
| `GET /?search=&category=<id>&in_menu=1` | Çeşit listesi (`[{id, name, category}]`); arama Türkçe karakterden bağımsız. `in_menu=1` aynı süzgeci uygular. |
| `GET /<id>/compare/?min_grams=&ordering=` | Çeşidin restoranlardaki fiyatları: `{product, count, results, in_menus}`. `in_menus`: bu çeşidi **içeren menüler** ("Menü olarak da var"), aynı satır biçiminde, en ucuz önce; gramaj süzgeci bunlara uygulanmaz. |

Karşılaştırma satırı: `id, name, product, description, price, grams, grams_display, image,
restaurant{id, name, average_rating, total_reviews, has_delivery, click_count}`.
Satırdaki `product` = `{id, name, category, includes: [{id, name}]}`; `includes` yalnızca
menü çeşitlerinde doludur (restoran menüsü `GET /api/restaurants/<id>/menu/` de aynı).
`ordering`: `price` (varsayılan, en ucuz önce), `grams`, `rating`; başına `-` ile ters.
Gramaj sıralamasında gramajı belirtilmeyenler sona gider.

Gramaj kuralları: gramaj yoksa `grams: null`, `grams_display: "Gramaj belirtilmemiş"`.
`min_grams` verilmezse gramajsız ürünler de listelenir; verilirse altındakiler **ve**
gramajsızlar çıkarılır. `price` JSON'da sayıdır. Pasif restoran ve satışta olmayan ürün görünmez.

Ürün/menü girişi şimdilik yönetici panelinden (`/admin/`) yapılır; işletme paneli 3. aşamada.

**Menü içerikleri:** `/admin/` → *Ürün çeşitleri* → menü çeşidini aç (ör. "Tavuk Tantuni + Ayran")
→ **İçerdiği çeşitler**'e Tavuk Tantuni ve Ayran'ı ekle. Adlardan öneri almak için
`python manage.py suggest_menu_contents` (yalnızca gösterir) / `--apply` (yalnızca ekler,
silmez). Öneriler adla eşleştirilir; panelden kontrol edilmeli.

### İstatistik — `/api/stats/` (madde 12)

| HTTP | Yol | Giriş | Açıklama |
|---|---|---|---|
| POST | `/api/stats/visit/` | — | Site ziyaretini kaydet. Gövde: `{visitor_id}` (isteğe bağlı; tarayıcıda `localStorage`'da saklanan rastgele kimlik, 8–64 karakter: harf, rakam, `-`, `_`). Aynı kimlik aynı gün bir kez sayılır. Yanıt `{counted}`. Sayfa açılışında **bir kez** çağır. |
| POST | `/api/restaurants/<id>/click/` | — | Restoran kartı tıklamasını kaydet. Yanıt `{restaurant, click_count}`. |
| GET | `/api/stats/` | — | `{total_site_visits, total_restaurant_clicks, total_registered_users, sponsored_restaurants}`. **Herkese açık** (ekip kararı: ana sayfada misafirler de görür). |
| GET | `/api/stats/restaurants/` | ✔ | Restoran bazında tıklanma: `[{id, name, click_count}]`, çoktan aza. |

Hepsi gerçek kayıtlardan hesaplanır. `total_registered_users` aktif olsun olmasın bütün hesaplar.
`sponsored_restaurants` aktif sponsorluğu olan aktif restoran sayısıdır.
Kayıt uçları herkese açık ve oran sınırlıdır (varsayılan 120/dk, `THROTTLE_TRACKING_RATE`).
Kişisel bilgi tutulmaz; tıklamada yalnızca girişliyse kullanıcı bağlanır.

### İşletme — `/api/business/` (madde 8, 9; hepsi giriş ister)

**Akış:** işletme sahibi normal üye olarak kayıt olur → başvuru gönderir → yönetici
işletmeyi telefonla arar, `/admin/` → *İşletme başvuruları*'nda "Telefonla doğrulandı"yı
işaretler, gerekirse mevcut restoranı seçer (boşsa yeni restoran açılır) → listede
"Seçili başvuruları onayla". Onaydan sonra başvuran hesap o restoranın işletme hesabıdır.

| HTTP | Yol | Açıklama |
|---|---|---|
| GET | `applications/` | Kendi başvurularım (`status`: `pending` / `approved` / `rejected`). |
| POST | `applications/` | Başvuru: `restaurant_name, contact_first_name, contact_last_name, phone, email, address`, isteğe bağlı `description`. Bekleyen başvuru varken yenisi açılamaz. |
| GET | `restaurants/` | Yönettiğim restoranlar. **Boş liste = işletme hesabı değil** (paneli gösterme). |
| GET / PATCH | `restaurants/<id>/` | Restoran bilgisi. Değiştirilebilir: `name, description, phone, package_phone, address, latitude, longitude, has_delivery, delivery_hours, cover_image` (fotoğraf için `multipart/form-data`, en çok 5 MB). Puan, yorum sayısı, aktiflik değiştirilemez. |
| PUT | `restaurants/<id>/hours/` | Haftalık saatlerin **tamamı**: `{"hours": [{"weekday": 0, "opens": "09:00", "closes": "22:00"}]}`. Gönderilmeyen gün kapalı; günde en çok 3 aralık. |
| GET / POST | `restaurants/<id>/menu/` | Menü (satışta olmayanlar dahil) / ürün ekle: `product` (çeşit id), `price`, isteğe bağlı `name, description, grams, image, is_available`. |
| PATCH / DELETE | `menu-items/<id>/` | Fiyat değiştir, düzenle / sil. |
| GET / POST | `restaurants/<id>/photos/` | Galeri / fotoğraf ekle (`multipart/form-data`: `image` zorunlu, en çok 5 MB; isteğe bağlı `caption` (≤120), `order` (küçük önce)). En çok 20 fotoğraf. |
| PATCH / DELETE | `photos/<id>/` | Açıklama/sıra değiştir / sil. Fotoğrafın kendisi değiştirilemez: silip yenisini ekle. |

Yöneticiler galeriye `/admin/` → *Restoranlar* → restoran sayfasındaki **Galeri** bölümünden de
fotoğraf ekler (işletme hesabı olmayan restoranlar için). Kendi restoranı olmayan kayda erişim `403`. Değişiklikler **hemen yayınlanır**; her biri
yöneticilere bildirim olarak düşer (`/admin/` → *İşletme değişiklikleri (bildirimler)*):
işletme, işlemi yapan hesap, ne değişti, eski ve yeni değer, tarih-saat. Hiçbir şey
değişmediyse bildirim açılmaz. Yönetici bildirimi seçip **"geri al"** diyebilir; kayıt
sonradan yeniden değiştiyse geri alma reddedilir (önce daha yeni değişiklik geri alınır).

**Kampanya ve sponsor başvurusu (işletme paneli, madde 10–11):**

| HTTP | Yol | Açıklama |
|---|---|---|
| GET / POST | `restaurants/<id>/campaigns/` | Kampanyalarım / yeni kampanya: `title, starts_at, ends_at` (ISO tarih-saat), isteğe bağlı `description, image`. Durum `pending` başlar. Yanıtta `status, is_live, admin_note`. |
| DELETE | `campaigns/<id>/` | Onay bekleyen kampanyayı geri çek (onaylıysa `400`). |
| GET | `restaurants/<id>/sponsor-applications/` | `{is_sponsored, results: [başvurular]}` |
| POST | `restaurants/<id>/sponsor-applications/` | Sponsor başvurusu: isteğe bağlı `message`. Bekleyen başvuru varken ya da zaten sponsorken `400`. Ücretsiz. |

"Öne Çıkanlar" alanındaki "Sponsor ol" bağlantısı: kullanıcı işletme hesabıysa bu forma,
değilse önce işletme başvurusu formuna gitmeli.

### Kampanyalar — `GET /api/campaigns/` (giriş gerekmez, madde 10)

Ana sayfadaki kampanya alanı: `[{id, title, description, image, starts_at, ends_at,
restaurant{id, name}}]`, bitişi en yakın önce. Yalnızca **yönetici onaylı**, başlangıcı gelmiş
ve bitişi gelmemiş kampanyalar döner; süresi dolan **kendiliğinden** düşer. Yönetici
`/admin/` → *Kampanyalar*'dan onaylar, reddeder ya da süresinden önce kaldırır.

### Sorun bildir — `POST /api/feedback/` (giriş gerekmez)

Sitedeki "Sorun bildir" formu. Token gelirse bildirim o kullanıcıya bağlanır.

| Alan | Zorunlu | Açıklama |
|---|---|---|
| `category` | ✔ | `bug` \| `suggestion` \| `complaint` \| `other` |
| `message` | ✔ | En az 10, en çok 2000 karakter (baştaki/sondaki boşluk sayılmaz). |
| `email` | — | Geçerli e-posta ya da boş. |
| `page_url` | — | Formun gönderildiği sayfa (en çok 500 karakter). |

Başarılıysa **201** ve `{id, category, message, email, page_url, created_at}`.
Hatada **400** ve alan alan Türkçe mesaj, örn. `{"message": ["Mesaj en az 10 karakter olmalı."]}`.
Çok sık gönderilirse **429** (varsayılan saatte 5, `THROTTLE_FEEDBACK_RATE`).
Yönetici `/admin/` → *Sorun bildirimleri*'nden listeler; durum **Yeni / İnceleniyor / Çözüldü**,
kategori ve tarihe göre süzülür, not eklenebilir. Durum değişiklikleri işlem kaydına düşer.

### Yorum şikâyeti ve moderasyon (madde 6)

| HTTP | Yol | Açıklama |
|---|---|---|
| GET | `/api/reviews/report-reasons/` | Şikâyet sebepleri: `[{key, label}]` — `insult, threat, spam, misleading, personal_info, other`. |
| POST | `/api/reviews/<id>/report/` | Şikâyet et: `reason`, `note` (`other` seçilirse zorunlu). Bir yorum kişi başı bir kez; kendi yorumu şikâyet edilemez. |

**Otomatik kontrol (yorum yazarken / düzenlerken):** yasaklı kelime listesindeki bir
ifadeyle başlayan kelime (Türkçe karakter ve büyük/küçük harf fark etmez, ekler yakalanır),
bağlantı (link) ya da aynı kişinin 24 saat içinde aynı metni tekrar göndermesi `400` döner;
mesaj `comment` alanındadır. Olumsuz eleştiri engellenmez. Yasaklı kelimeler `/admin/` →
*Yasaklı kelimeler*'den yönetilir (liste başlangıçta boştur).

**Yönetici:** şikâyetler *Yorum şikâyetleri*'ne düşer; "Yorumu bırak" ya da "Yorumu kaldır".
Kaldırılan yorum silinmez, **gizlenir**: listelerde, profilde ve puan hesabında görünmez;
*Yorumlar* sayfasından geri yüklenebilir. Kullanıcıya yasak veya ceza uygulanmaz.

### Yönetici işlem kaydı (madde 14)

Yönetici panelindeki her ekleme / değiştirme / silme, başvuru onayı / reddi ve geri alma
*Yönetici işlem kayıtları*'na yazılır: yönetici, tarih, işlem türü, etkilenen kayıt,
eski / yeni değerler (parolalar yazılmaz). Bu kayıtlar panelde **salt okunurdur**:
değiştirilemez, silinemez. **2 yıldan eski** işlem kayıtları ve işletme değişiklikleri, yeni bir
kayıt yazıldığında kendiliğinden silinir (`audit/retention.py`). Çoka çok alanlar da (ör. menülerin "İçerdiği çeşitler"i) yazılır.
SQL/pgAdmin ile yapılan değişiklikler **kaydedilmez**.

Bir hesap silinince (kendisi ya da yönetici silsin) kullanıcı adı işletme değişikliklerinden ve
işlem kayıtlarından silinir, yerine "Silinmiş kullanıcı" yazılır. Kişinin ad, e-posta, telefon,
adres ve yorum metni gibi eski/yeni değerleri de "Silindi" olur; kaydın kendisi kalır. İşlemi
yapan **yöneticinin** adı, izlenebilirlik için hesabı silinse de korunur. Üç ekip üyesine yönetici hesabı:
`python manage.py createsuperuser` (her biri kendi hesabını açar).

## Yayına alma (Render + Neon + Cloudinary)

Hepsi ücretsiz. Veritabanı zaten Neon'da; backend Render'da, fotoğraflar Cloudinary'de çalışır.
Depo kökündeki `render.yaml` kurulumu tarif eder (derleme, `collectstatic`, `migrate`, gunicorn).

1. **Cloudinary:** cloudinary.com'da ücretsiz hesap aç → panelde (Dashboard) **API environment
   variable** satırındaki `cloudinary://...` değerini kopyala (gizlidir).
2. **Render:** render.com'a GitHub hesabıyla gir → **New → Blueprint** → `OBUMU` deposunu seç.
   Render şu gizli değerleri sorar:
   - `DATABASE_URL` → Neon "Connect" adresi (`.env`'deki ile aynı)
   - `EMAIL_HOST_USER` → `obumu33@gmail.com`, `EMAIL_HOST_PASSWORD` → Gmail uygulama şifresi
   - `CLOUDINARY_URL` → 1. adımdaki değer
   - `CORS_ALLOWED_ORIGINS` → frontend'in adresi (ör. `https://obumu.netlify.app`; bilinmiyorsa
     şimdilik `http://localhost:5173`, sonra Render → Environment'tan değiştirilir)
   `DJANGO_SECRET_KEY` Render tarafından üretilir. **Apply** → ilk kurulum birkaç dakika sürer.
3. Adres `https://obumu-backend.onrender.com` gibi olur. Kontrol: `.../api/restaurants/` 35
   restoran döner, `.../admin/` yönetici paneli açılır (hesaplar Neon'da olduğu için aynıdır).
4. Doğrulama e-postalarındaki bağlantı kendiliğinden bu adresi kullanır.

Bilinmesi gerekenler:
- Ücretsiz Render 15 dakika istek gelmezse uyur; ilk istek ~1 dakika sürebilir.
- `main` dalına her `git push`ta Render yeniden kurar ve `migrate` çalıştırır.
- Hatalar Render → **Logs** sekmesinde görünür.
- Yayında `DJANGO_DEBUG=False`: HTTPS zorunlu, çerezler güvenli, hata sayfası ayrıntı göstermez.

### Frontend'in backend'e bağlanması

- API adresi tek bir yerde tutulmalı (Vite ise `.env` → `VITE_API_URL=https://obumu-backend.onrender.com`).
- Giriş sonrası dönen `token`, isteklerde `Authorization: Token <token>` başlığıyla gönderilir.
- Frontend'in yayındaki adresi `CORS_ALLOWED_ORIGINS`'e eklenmezse tarayıcı istekleri engeller.
- **Frontend de Render'da (Static Site) yayınlanacak** (ekip kararı). Kod depoya `frontend/`
  olarak yüklenince `render.yaml`'daki kapalı "FRONTEND" bölümü açılır; Render ayrıca
  `VITE_API_URL` (backend adresi) sorar. Vite değişkeni derleme anında koda gömüldüğü için
  değiştirilirse frontend yeniden kurulmalı (Render → Manual Deploy).
- Backend'de `CORS_ALLOWED_ORIGINS` = `http://localhost:5173,https://obumu-frontend.onrender.com`
  (Render adı doluysa sonuna ek alır; gerçek adresi Render panelinden kontrol et).

## Google: site haritası ve robots.txt

Backend `GET /sitemap.xml` (ana sayfa, restoranlar, karşılaştırma, kampanyalar ve her aktif
restoranın `/restoran/<id>` sayfası; 1 saat önbellek) ve `GET /robots.txt` üretir. Bağlantılar
`SITE_URL` ayarına göre yazılır (varsayılan `https://obumu.com.tr`). `render.yaml`'daki frontend
yönlendirmesi sayesinde ikisi de sitenin kendi adresinden açılır:
`https://obumu.com.tr/sitemap.xml`. Frontend'e ayrıca `robots.txt` **eklenmemeli**.
Google Search Console'da site haritası olarak `https://obumu.com.tr/sitemap.xml` gönderilir.

## SQL/pgAdmin ile veri girildikten sonra

Menü veya yorum doğrudan SQL ile girilirse Django'nun otomatik hesaplaması çalışmaz
(`average_price`, `average_rating`, `total_reviews` boş/eski kalır). Girişten sonra:

```bash
python manage.py recalculate_restaurant_stats            # DRY-RUN: neyin değişeceğini gösterir
python manage.py recalculate_restaurant_stats --apply    # yazar (tekrar çalıştırmak zararsız)
```

## Çalışma saatlerini içe aktarma

```bash
python manage.py import_opening_hours            # DRY-RUN: ne yazılacağını ve elle girilecekleri gösterir
python manage.py import_opening_hours --apply    # ayrıştırılabilenleri yazar
python manage.py import_opening_hours -v 2       # her restoranın gün gün saatlerini de listeler
```

Restoranların serbest metin `opening_hours` alanını gün gün kayda çevirir. Zaten saati
olan restorana dokunmaz. Anlamı kesin olmayanlar (mevsimlik "Yaz/Kış", "teyit bekliyor")
yazılmaz, elle girilmek üzere listelenir — Neon'da şu an 5 restoran böyle (aşağıya bak).

## 35 restoranı içe aktarma

```bash
python manage.py import_restaurants            # DRY-RUN: hiçbir şey yazmaz
python manage.py import_restaurants --apply    # eksik kayıtları ekler
python manage.py import_restaurants --file baska.json --apply
```

Güvenlik: silmez, mevcut kaydı **güncellemez**, tekrar çalıştırınca çift eklemez,
`restaurant_id`'yi birincil anahtar olarak korur, aynı id'de *farklı* restoran varsa
hiçbir şey yazmadan hata verir. `created_at` içe aktarılmaz (kaynakta saat dilimi yok);
`average_price` kaynakta boş olduğu için boş kalır.

## Açık konular (karar/doğrulama bekleyen)

1. **Elle girilmesi gereken çalışma saatleri (5 restoran):** #1 Kırmızı Tantuni ("teyit
   bekliyor"), #9 Sokak Cafe, #27 Atom Dünyası, #30 Köşem Restoran, #33 Poyraz Lokantası
   (mevsimlik Yaz/Kış). Hangi ayların "yaz" sayılacağı belli değil; saatler girilene kadar
   bu restoranlarda `is_open: null`. Yönetici panelinden girilebilir.
2. **Yasaklı kelime listesi boş:** ekip yönetici panelinden kelimeleri girmeli.
3. **`radius` birimi:** kodda km varsayıldı (belgede birim yok). Frontend ile teyit edilmeli.
4. **E-posta hesabı:** ekibin ortak Gmail hesabı ve uygulama şifresi `.env`'e girilmeli
   (yukarıdaki "E-posta" bölümü). Girilene kadar e-postalar yalnızca terminale yazılır.
5. **Telefon biçimi:** yalnızca temel bir kural uygulanıyor (yukarıda); ülkeye özel doğrulama yok.
