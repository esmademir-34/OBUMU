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

## API

Varsayılan izin **IsAuthenticated**'dır; herkese açık uçlar `permission_classes` ile
açıkça belirtilmiştir. Kimlik doğrulama: `Authorization: Token <token>`.

### Kullanıcı — `/api/users/`

| HTTP | Yol | Açıklama |
|---|---|---|
| POST | `register/` | `username, email, password, phone` zorunlu; `first_name, last_name` isteğe bağlı. Hesap pasif açılır, doğrulama e-postası gider. Yanıt: `201` + `username, email, first_name, last_name` (parola/telefon dönmez). E-posta gönderilemezse `503` ve kayıt geri alınır. |
| GET | `verify/<uidb64>/<token>/` | E-posta doğrulama. |
| POST | `login/` | `email, password` → `{message, token, user}`. Yanlış bilgi `401`, doğrulanmamış hesap `403`. |
| GET/PATCH | `profile/` | `first_name, last_name, phone, profile_photo` (multipart). `profile_photo: null` fotoğrafı kaldırır. |
| POST | `change-password/` | `old_password, new_password`; eski token iptal edilir. |
| POST | `logout/` | Token'ı siler. |
| GET | `profiles/<username>/` | Başka bir üyenin profili (giriş ister): `username, first_name, last_name, profile_photo, date_joined, total_reviews, average_score_given, is_me`. E-posta, telefon ve favoriler **asla** dönmez. Pasif/olmayan kullanıcı `404`. |
| GET | `profiles/<username>/reviews/` | O üyenin yorumları ve puanları, en yeni önce (yorum formatı aşağıda; sayfalı). |

Telefon: boşluk/tire/parantez atılır (`0555 111 22 33` → `05551112233`); en az 10 rakam,
isteğe bağlı baştaki `+`, en fazla 15 karakter.
`register` ve `login` oran sınırlıdır (varsayılan 10/dk ve 10/saat; aşılırsa `429`).

### Restoran — `/api/restaurants/` (salt okunur)

Erişim: üye olmayanlar yalnızca ana sayfayı görür. Ana sayfa kartları ve harita için
liste ve `nearby/` herkese açık; detay ve menü **giriş ister** (girişsiz `401`).

| Yol | Giriş | Açıklama |
|---|---|---|
| `GET /` | — | Sayfalı liste (`count, next, previous, results`). |
| `GET /nearby/?lat=&lon=[&radius=]` | — | Konuma göre en yakından uzağa. `radius` **kilometre**; verilmezse sınır yok. |
| `GET /<id>/` | ✔ | Detay. Pasif restoran `404`. |
| `GET /<id>/menu/[?category=&min_grams=]` | ✔ | Restoranın menüsü (yemek türü ve ada göre, Türk alfabesiyle sıralı). |
| `GET /<id>/reviews/` | ✔ | Yorumlar, en yeni önce; sayfalı (10'ar, `page_size` en çok 50). |
| `POST /<id>/reviews/` | ✔ | Yorum yaz (aşağıya bak). |
| `GET /<id>/ratings/` | ✔ | Genel puan + 5 kategorinin ayrı ortalaması. |
| `PUT /<id>/favorite/` | ✔ | Favorilere ekle (`201`; zaten favoriyse `200`). |
| `DELETE /<id>/favorite/` | ✔ | Favorilerden çıkar (`200`; zaten değilse de `200`). |

Her restoran kaydında ayrıca `favorites_count` (kaç kişi favoriledi; herkese açık sayı) ve
`is_favorite` (giriş yapan kullanıcının favorisi mi; girişsizse `false`) bulunur.
Favori ekle/çıkar yanıtı: `{restaurant, is_favorite, favorites_count}`.

**Favori listem** — `GET /api/favorites/` (giriş ister): yalnızca giriş yapan kullanıcının
favori restoranları, en son eklenen önce, restoran listesiyle aynı formatta ve sayfalı.
Başka birinin favorilerini görmenin bir yolu yoktur (madde 2 ve 7).

Liste parametreleri: `search` (ad, açıklama, adres; Türkçe karakterden/büyük-küçük harften
bağımsız, çok kelimede hepsi aranır), `district`, `city`, `has_delivery=true|false`,
`min_rating=0..5`, `ordering` (`name, average_rating, total_reviews, created_at`,
başına `-` ile ters; konum varsa `distance`), `lat`+`lon`(+`radius`), `page`, `page_size` (en çok 100).
Geçersiz parametre `400` döner (sessizce yok sayılmaz). `latitude, longitude, average_rating`
JSON'da **sayı**dır. Konum verildiğinde her kayıtta `distance_km` bulunur.

**Henüz yok (bilerek):** `is_open` filtresi (`400` döner; çalışma saatleri serbest metin,
yapılandırılmış model gelince eklenecek) ve `featured/` (kriter netleşmedi, aşağıya bak).

### Yorum ve puan — `/api/restaurants/<id>/reviews/`, `/api/reviews/<id>/` (hepsi giriş ister)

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

### Ürün ve fiyat karşılaştırma — `/api/products/` (hepsi giriş ister)

Yapı: **yemek türü** (`Döner`) → **ürün çeşidi** (`Tavuk Döner`, `Et Döner`) →
**menü ürünü** (bir restoranda o çeşit: fiyat, gramaj). Karşılaştırma çeşit üzerinden yapılır.

| Yol | Açıklama |
|---|---|
| `GET /categories/` | Yemek türleri ve çeşitleri: `[{id, name, products: [{id, name}]}]`. |
| `GET /?search=&category=<id>` | Çeşit listesi (`[{id, name, category}]`); arama Türkçe karakterden bağımsız. |
| `GET /<id>/compare/?min_grams=&ordering=` | Çeşidin restoranlardaki fiyatları: `{product, count, results}`. |

Karşılaştırma satırı: `id, name, product, description, price, grams, grams_display, image,
restaurant{id, name, average_rating, total_reviews, has_delivery}`.
`ordering`: `price` (varsayılan, en ucuz önce), `grams`, `rating`; başına `-` ile ters.
Gramaj sıralamasında gramajı belirtilmeyenler sona gider.

Gramaj kuralları: gramaj yoksa `grams: null`, `grams_display: "Gramaj belirtilmemiş"`.
`min_grams` verilmezse gramajsız ürünler de listelenir; verilirse altındakiler **ve**
gramajsızlar çıkarılır. `price` JSON'da sayıdır. Pasif restoran ve satışta olmayan ürün görünmez.

Ürün/menü girişi şimdilik yönetici panelinden (`/admin/`) yapılır; işletme paneli 3. aşamada.
Restoran kartı tıklanma sayısı istatistik modülüyle (2. aşama) karşılaştırmaya eklenecek.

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

1. **Neon:** hangi proje güncel (`my-neon-project` / `twilight-surf-72375051`) ve gerçek
   kolonlar doğrulanmadı. Bu yüzden DB'ye bağlanılmadı, SQL taslağı çalıştırılmadı.
2. **`featured/` kriteri:** editör seçimi mi, puana göre mi, sponsorlu mu? Sponsorlu içerik
   "Sponsorlu" etiketi taşımalı ve organik sıralamayı gizlice değiştirmemeli; bu yüzden uydurulmadı.
3. **`radius` birimi:** kodda km varsayıldı (belgede birim yok). Frontend ile teyit edilmeli.
4. **Doğrulama e-postası:** gerçek SMTP sağlayıcısı belli değil; süresi dolan/kaybolan
   bağlantı için "yeniden gönder" uç noktası yok (belgede tanımlı değil).
5. **Telefon biçimi:** yalnızca temel bir kural uygulanıyor (yukarıda); ülkeye özel doğrulama yok.
