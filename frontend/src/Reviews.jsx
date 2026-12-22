import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import './Reviews.css'

const API_URL = import.meta.env.VITE_API_URL

// Puan verilen 5 kategori (backend'deki alan adlarıyla)
const KATEGORILER = [
  { alan: 'score_overall', etiket: 'Genel memnuniyet' },
  { alan: 'score_taste', etiket: 'Lezzet' },
  { alan: 'score_value', etiket: 'Fiyat / performans' },
  { alan: 'score_service', etiket: 'Hizmet' },
  { alan: 'score_cleanliness', etiket: 'Temizlik' },
]

const BOS_PUANLAR = {
  score_overall: 0,
  score_taste: 0,
  score_value: 0,
  score_service: 0,
  score_cleanliness: 0,
}

const EN_FAZLA_FOTO = 5
const EN_BUYUK_FOTO = 5 * 1024 * 1024

// Tarihi "16 Aralık 2026" biçiminde yazar
function tarihYaz(tarih) {
  return new Date(tarih).toLocaleDateString('tr-TR', { day: 'numeric', month: 'long', year: 'numeric' })
}

// Tıklanabilir 5 yıldız
function YildizSec({ deger, degistir }) {
  return (
    <div className="star-picker">
      {[1, 2, 3, 4, 5].map((sayi) => (
        <button
          type="button"
          key={sayi}
          className={sayi <= deger ? 'star star-on' : 'star'}
          onClick={() => degistir(sayi)}
          aria-label={`${sayi} yıldız`}
        >
          ★
        </button>
      ))}
    </div>
  )
}

function Reviews({ restaurantId }) {
  const navigate = useNavigate()
  const token = localStorage.getItem('obumu_token')
  // Yorumları okumak herkese açık; giriş yapılmışsa token da gönderilir ("benim yorumum" için)
  const okumaBasliklari = token ? { Authorization: `Token ${token}` } : {}

  const [puanlar, setPuanlar] = useState(null)
  const [yorumlar, setYorumlar] = useState([])
  const [sonrakiSayfa, setSonrakiSayfa] = useState(null)
  const [yukleniyor, setYukleniyor] = useState(true)

  // Form
  const [formAcik, setFormAcik] = useState(false)
  const [duzenlenen, setDuzenlenen] = useState(null)
  const [formPuanlari, setFormPuanlari] = useState(BOS_PUANLAR)
  const [yorumMetni, setYorumMetni] = useState('')
  const [yeniFotolar, setYeniFotolar] = useState([])
  const [silinecekFotolar, setSilinecekFotolar] = useState([])
  const [gonderiliyor, setGonderiliyor] = useState(false)
  const [formHatasi, setFormHatasi] = useState('')
  const [silinecekYorum, setSilinecekYorum] = useState(null)
  
  // Şikâyet
  const [sebepler, setSebepler] = useState([])
  const [sikayetEdilen, setSikayetEdilen] = useState(null)
  const [sikayetSebebi, setSikayetSebebi] = useState('')
  const [sikayetNotu, setSikayetNotu] = useState('')
  const [sikayetHatasi, setSikayetHatasi] = useState('')
  const [sikayetEdilenler, setSikayetEdilenler] = useState([])

  // Oturumun süresi dolduysa Giriş sayfasına gönder
  function girisKontrol(response) {
    if (response.status === 401) {
      localStorage.removeItem('obumu_token')
      localStorage.removeItem('obumu_user')
      navigate('/giris')
      return false
    }
    return true
  }

  // Kategori ortalamalarını getir
  function puanlariGetir() {
    fetch(`${API_URL}/api/restaurants/${restaurantId}/ratings/`, { headers: okumaBasliklari })
      .then((r) => (girisKontrol(r) && r.ok ? r.json() : null))
      .then((data) => setPuanlar(data))
      .catch(() => {})
  }

  // Yorumları getir (sayfa 1 ya da "Daha fazla" ile sonraki sayfa)
  function yorumlariGetir(adres, ekle) {
    setYukleniyor(true)
    fetch(adres, { headers: okumaBasliklari })
      .then((r) => (girisKontrol(r) && r.ok ? r.json() : null))
      .then((data) => {
        if (!data) return
        setYorumlar((onceki) => (ekle ? [...onceki, ...data.results] : data.results))
        setSonrakiSayfa(data.next)
      })
      .catch(() => {})
      .finally(() => setYukleniyor(false))
  }

  function hepsiniYenile() {
    puanlariGetir()
    yorumlariGetir(`${API_URL}/api/restaurants/${restaurantId}/reviews/`, false)
  }

  useEffect(() => {
    hepsiniYenile()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [restaurantId])

  // Formu aç: yeni yorum ya da kendi yorumunu düzenleme
  function formuAc(yorum) {
    // Yorum yazmak giriş ister
    if (!token) {
      navigate('/giris')
      return
    }
    setFormHatasi('')
    setYeniFotolar([])
    setSilinecekFotolar([])
    if (yorum) {
      setDuzenlenen(yorum)
      setFormPuanlari({
        score_overall: yorum.score_overall,
        score_taste: yorum.score_taste,
        score_value: yorum.score_value,
        score_service: yorum.score_service,
        score_cleanliness: yorum.score_cleanliness,
      })
      setYorumMetni(yorum.comment)
    } else {
      setDuzenlenen(null)
      setFormPuanlari(BOS_PUANLAR)
      setYorumMetni('')
    }
    setFormAcik(true)
  }

  function formuKapat() {
    setFormAcik(false)
    setDuzenlenen(null)
    setFormHatasi('')
  }

  // Fotoğraf seçilince: en fazla 5 ve her biri en çok 5 MB
  function fotoSec(e) {
    const secilen = Array.from(e.target.files)
    const mevcut = duzenlenen ? duzenlenen.photos.length - silinecekFotolar.length : 0
    const izin = EN_FAZLA_FOTO - mevcut - yeniFotolar.length
    const buyuk = secilen.filter((f) => f.size > EN_BUYUK_FOTO)
    if (buyuk.length > 0) {
      setFormHatasi('Her fotoğraf en fazla 5 MB olabilir.')
    } else if (secilen.length > izin) {
      setFormHatasi(`Bir yoruma en fazla ${EN_FAZLA_FOTO} fotoğraf eklenebilir.`)
    } else {
      setFormHatasi('')
      setYeniFotolar([...yeniFotolar, ...secilen])
    }
    e.target.value = ''
  }

  // Backend'den gelen hata mesajını okunur hale getirir
  function hataMetni(data) {
    if (!data) return 'Yorum gönderilemedi. Lütfen biraz sonra tekrar dene.'
    if (typeof data === 'string') return data
    const ilk = Object.values(data)[0]
    return Array.isArray(ilk) ? ilk[0] : String(ilk)
  }

  // Yorumu gönder (yeni ise POST, düzenleme ise PATCH)
  function gonder(e) {
    e.preventDefault()
    if (Object.values(formPuanlari).some((p) => p === 0)) {
      setFormHatasi('Lütfen 5 kategorinin hepsine puan ver.')
      return
    }
    if (yorumMetni.trim() === '') {
      setFormHatasi('Lütfen bir yorum yaz.')
      return
    }

    let govde
    const basliklar = { Authorization: `Token ${token}` }
    if (yeniFotolar.length > 0 || silinecekFotolar.length > 0) {
      govde = new FormData()
      Object.entries(formPuanlari).forEach(([alan, puan]) => govde.append(alan, puan))
      govde.append('comment', yorumMetni.trim())
      yeniFotolar.forEach((foto) => govde.append('photos', foto))
      silinecekFotolar.forEach((fotoId) => govde.append('remove_photo_ids', fotoId))
    } else {
      basliklar['Content-Type'] = 'application/json'
      govde = JSON.stringify({ ...formPuanlari, comment: yorumMetni.trim() })
    }

    const adres = duzenlenen
      ? `${API_URL}/api/reviews/${duzenlenen.id}/`
      : `${API_URL}/api/restaurants/${restaurantId}/reviews/`

    setGonderiliyor(true)
    setFormHatasi('')
    fetch(adres, { method: duzenlenen ? 'PATCH' : 'POST', headers: basliklar, body: govde })
      .then(async (r) => {
        if (!girisKontrol(r)) return
        if (r.ok) {
          formuKapat()
          hepsiniYenile()
        } else {
          const data = await r.json().catch(() => null)
          setFormHatasi(hataMetni(data))
        }
      })
      .catch(() => setFormHatasi('Bağlantı kurulamadı. Lütfen tekrar dene.'))
      .finally(() => setGonderiliyor(false))
  }

  // Kendi yorumunu sil
  function yorumuSil(yorumId) {
    fetch(`${API_URL}/api/reviews/${yorumId}/`, {
      method: 'DELETE',
      headers: { Authorization: `Token ${token}` },
    })
      .then((r) => {
        if (!girisKontrol(r)) return
        setSilinecekYorum(null)
        hepsiniYenile()
      })
      .catch(() => {})
  }

   // Şikâyet formunu aç (sebepler bir kez getirilir)
  function sikayetAc(yorumId) {
    // Şikâyet etmek giriş ister
    if (!token) {
      navigate('/giris')
      return
    }
    setSikayetEdilen(yorumId)
    setSikayetSebebi('')
    setSikayetNotu('')
    setSikayetHatasi('')
    if (sebepler.length > 0) return
    fetch(`${API_URL}/api/reviews/report-reasons/`, { headers: { Authorization: `Token ${token}` } })
      .then((r) => (girisKontrol(r) && r.ok ? r.json() : []))
      .then((data) => setSebepler(data))
      .catch(() => {})
  }

  // Şikâyeti gönder
  function sikayetGonder(yorumId) {
    if (sikayetSebebi === '') {
      setSikayetHatasi('Lütfen bir sebep seç.')
      return
    }
    if (sikayetSebebi === 'other' && sikayetNotu.trim() === '') {
      setSikayetHatasi('"Diğer" seçtiysen kısaca açıkla.')
      return
    }
    fetch(`${API_URL}/api/reviews/${yorumId}/report/`, {
      method: 'POST',
      headers: { Authorization: `Token ${token}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ reason: sikayetSebebi, note: sikayetNotu.trim() }),
    })
      .then(async (r) => {
        if (!girisKontrol(r)) return
        if (r.ok) {
          setSikayetEdilenler([...sikayetEdilenler, yorumId])
          setSikayetEdilen(null)
        } else {
          const data = await r.json().catch(() => null)
          setSikayetHatasi(hataMetni(data))
        }
      })
      .catch(() => setSikayetHatasi('Bağlantı kurulamadı. Lütfen tekrar dene.'))
  }
  const toplamYorum = puanlar?.total_reviews ?? 0

  return (
    <section className="detail-box reviews-box">
      <div className="reviews-head">
        <h2>Yorumlar ve Puanlar</h2>
        {!formAcik && (
          <button className="review-write-button" onClick={() => formuAc(null)}>
            Yorum yaz
          </button>
        )}
      </div>

      {/* PUAN ÖZETİ */}
      {puanlar && toplamYorum > 0 && (
        <div className="ratings-summary">
          <div className="ratings-big">
            <strong>{Number(puanlar.average_rating).toLocaleString('tr-TR')}</strong>
            <span>/ 5</span>
            <small>{toplamYorum} değerlendirme</small>
          </div>
          <ul className="ratings-bars">
            {puanlar.categories.map((kategori) => (
              <li key={kategori.key}>
                <span>{kategori.label}</span>
                <div className="ratings-bar">
                  <div style={{ width: `${((kategori.average ?? 0) / 5) * 100}%` }} />
                </div>
                <b>{kategori.average !== null ? Number(kategori.average).toLocaleString('tr-TR') : '—'}</b>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* YORUM FORMU */}
      {formAcik && (
        <form className="review-form" onSubmit={gonder}>
          <h3>{duzenlenen ? 'Yorumunu düzenle' : 'Yorumunu yaz'}</h3>

          <div className="review-form-scores">
            {KATEGORILER.map((k) => (
              <div className="review-form-score" key={k.alan}>
                <span>{k.etiket}</span>
                <YildizSec
                  deger={formPuanlari[k.alan]}
                  degistir={(puan) => setFormPuanlari({ ...formPuanlari, [k.alan]: puan })}
                />
              </div>
            ))}
          </div>

          <textarea
            placeholder="Deneyimini anlat..."
            maxLength={2000}
            value={yorumMetni}
            onChange={(e) => setYorumMetni(e.target.value)}
          />
          <small className="review-count">{yorumMetni.length} / 2000</small>

          {/* FOTOĞRAFLAR */}
          <div className="review-photos-edit">
            {duzenlenen &&
              duzenlenen.photos
                .filter((foto) => !silinecekFotolar.includes(foto.id))
                .map((foto) => (
                  <div className="review-thumb" key={foto.id}>
                    <img src={foto.image} alt="" />
                    <button type="button" onClick={() => setSilinecekFotolar([...silinecekFotolar, foto.id])}>
                      ×
                    </button>
                  </div>
                ))}
            {yeniFotolar.map((foto, sira) => (
              <div className="review-thumb" key={sira}>
                <img src={URL.createObjectURL(foto)} alt="" />
                <button type="button" onClick={() => setYeniFotolar(yeniFotolar.filter((_, i) => i !== sira))}>
                  ×
                </button>
              </div>
            ))}
            <label className="review-photo-add">
              + Fotoğraf
              <input type="file" accept="image/*" multiple onChange={fotoSec} />
            </label>
          </div>
          <small className="review-hint">En fazla 5 fotoğraf, her biri en çok 5 MB.</small>

          {formHatasi && <p className="review-error">{formHatasi}</p>}

          <div className="review-form-buttons">
            <button type="submit" className="review-send" disabled={gonderiliyor}>
              {gonderiliyor ? 'Gönderiliyor...' : duzenlenen ? 'Kaydet' : 'Gönder'}
            </button>
            <button type="button" className="review-cancel" onClick={formuKapat}>
              Vazgeç
            </button>
          </div>
        </form>
      )}

      {/* YORUM LİSTESİ */}
      {!yukleniyor && yorumlar.length === 0 && (
        <p className="detail-muted">Henüz yorum yok. İlk yorumu sen yaz!</p>
      )}

      <ul className="review-list">
        {yorumlar.map((yorum) => (
          <li key={yorum.id} className="review-item">
            <div className="review-top">
              <div className="review-avatar">
                {yorum.user.profile_photo ? (
                  <img src={yorum.user.profile_photo} alt="" />
                ) : (
                  (yorum.user.first_name || yorum.user.username).charAt(0).toUpperCase()
                )}
              </div>
              <div className="review-who">
                <strong>{yorum.user.first_name || yorum.user.username}</strong>
                <small>{tarihYaz(yorum.created_at)}</small>
              </div>
              <span className="review-score">⭐ {Number(yorum.average_score).toLocaleString('tr-TR')}</span>
            </div>

            <p className="review-comment">{yorum.comment}</p>

            {yorum.photos.length > 0 && (
              <div className="review-photos">
                {yorum.photos.map((foto) => (
                  <a key={foto.id} href={foto.image} target="_blank" rel="noreferrer">
                    <img src={foto.image} alt="" />
                  </a>
                ))}
              </div>
            )}

                        {!yorum.is_mine && (
              <div className="review-actions">
                {sikayetEdilenler.includes(yorum.id) ? (
                  <span>Şikâyetin alındı, teşekkürler. İnceleyeceğiz.</span>
                ) : (
                  sikayetEdilen !== yorum.id && (
                    <button className="review-report-link" onClick={() => sikayetAc(yorum.id)}>
                      Şikâyet et
                    </button>
                  )
                )}
              </div>
            )}

            {sikayetEdilen === yorum.id && (
              <div className="review-report">
                <strong>Bu yorumu neden şikâyet ediyorsun?</strong>
                <div className="review-report-reasons">
                  {sebepler.map((sebep) => (
                    <label key={sebep.key}>
                      <input
                        type="radio"
                        name={`sebep-${yorum.id}`}
                        value={sebep.key}
                        checked={sikayetSebebi === sebep.key}
                        onChange={() => setSikayetSebebi(sebep.key)}
                      />
                      {sebep.label}
                    </label>
                  ))}
                </div>
                <textarea
                  placeholder={sikayetSebebi === 'other' ? 'Kısaca açıkla (zorunlu)' : 'Eklemek istediğin bir not (isteğe bağlı)'}
                  value={sikayetNotu}
                  onChange={(e) => setSikayetNotu(e.target.value)}
                />
                {sikayetHatasi && <p className="review-error">{sikayetHatasi}</p>}
                <div className="review-form-buttons">
                  <button className="review-send" onClick={() => sikayetGonder(yorum.id)}>
                    Şikâyet et
                  </button>
                  <button className="review-cancel" onClick={() => setSikayetEdilen(null)}>
                    Vazgeç
                  </button>
                </div>
              </div>
            )}
            {yorum.is_mine && (
              <div className="review-actions">
                {silinecekYorum === yorum.id ? (
                  <>
                    <span>Yorumun silinsin mi?</span>
                    <button onClick={() => yorumuSil(yorum.id)}>Evet, sil</button>
                    <button onClick={() => setSilinecekYorum(null)}>Vazgeç</button>
                  </>
                ) : (
                  <>
                    <button onClick={() => formuAc(yorum)}>Düzenle</button>
                    <button onClick={() => setSilinecekYorum(yorum.id)}>Sil</button>
                  </>
                )}
              </div>
            )}
          </li>
        ))}
      </ul>

      {sonrakiSayfa && (
        <button className="review-more" onClick={() => yorumlariGetir(sonrakiSayfa, true)} disabled={yukleniyor}>
          {yukleniyor ? 'Yükleniyor...' : 'Daha fazla yorum'}
        </button>
      )}
    </section>
  )
}

export default Reviews