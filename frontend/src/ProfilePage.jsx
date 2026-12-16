import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import './App.css'
import Header from './Header.jsx'
import PageDecorations from './PageDecorations.jsx'
import Footer from './Footer.jsx'
import './ProfilePage.css'

const API_URL = import.meta.env.VITE_API_URL

const SEKMELER = [
  { kod: 'profil', etiket: 'Profilim' },
  { kod: 'yorumlar', etiket: 'Yorumlarım' },
  { kod: 'favoriler', etiket: 'Favorilerim' },
]

// Tarihi "16 Aralık 2026" biçiminde yazar
function tarihYaz(tarih, ayYil) {
  const secenek = ayYil ? { month: 'long', year: 'numeric' } : { day: 'numeric', month: 'long', year: 'numeric' }
  return new Date(tarih).toLocaleDateString('tr-TR', secenek)
}

// Backend'den gelen hata mesajlarını tek bir yazıya çevirir
function hataYazisi(data) {
  if (!data || typeof data !== 'object') return 'Bir sorun oluştu. Lütfen tekrar dene.'
  const mesajlar = []
  for (const deger of Object.values(data)) {
    if (Array.isArray(deger)) mesajlar.push(...deger)
    else if (typeof deger === 'string') mesajlar.push(deger)
  }
  return mesajlar.length > 0 ? mesajlar.join(' ') : 'Bir sorun oluştu. Lütfen tekrar dene.'
}

function ProfilePage() {
  const navigate = useNavigate()
  const [adresParametreleri, setAdresParametreleri] = useSearchParams()
  const sekme = adresParametreleri.get('sekme') ?? 'profil'

  const token = localStorage.getItem('obumu_token')
  const headers = { Authorization: `Token ${token}` }

  const [profil, setProfil] = useState(null)
  const [ozet, setOzet] = useState(null)
  const [form, setForm] = useState({ first_name: '', last_name: '', phone: '' })
  const [yeniFoto, setYeniFoto] = useState(null)
  const [fotoSilinsin, setFotoSilinsin] = useState(false)
  const [profilMesaji, setProfilMesaji] = useState(null)
  const [kaydediliyor, setKaydediliyor] = useState(false)

  const [sifre, setSifre] = useState({ eski: '', yeni: '', yeniTekrar: '' })
  const [sifreMesaji, setSifreMesaji] = useState(null)

  const [yorumlar, setYorumlar] = useState([])
  const [yorumSonraki, setYorumSonraki] = useState(null)
  const [favoriler, setFavoriler] = useState([])
  const [favorilerYuklendi, setFavorilerYuklendi] = useState(false)

  // Oturum yoksa ya da süresi dolduysa Giriş sayfasına gönder
  function girisKontrol(response) {
    if (response.status === 401) {
      localStorage.removeItem('obumu_token')
      localStorage.removeItem('obumu_user')
      navigate('/giris')
      return false
    }
    return true
  }

  // 1) Profil bilgileri ve özet (yorum sayısı, verdiği ortalama puan)
  useEffect(() => {
    if (!token) {
      navigate('/giris')
      return
    }
    fetch(`${API_URL}/api/users/profile/`, { headers })
      .then((r) => (girisKontrol(r) && r.ok ? r.json() : null))
      .then((data) => {
        if (!data) return
        setProfil(data)
        setForm({ first_name: data.first_name ?? '', last_name: data.last_name ?? '', phone: data.phone ?? '' })
        return fetch(`${API_URL}/api/users/profiles/${encodeURIComponent(data.username)}/`, { headers })
      })
      .then((r) => (r && r.ok ? r.json() : null))
      .then((data) => data && setOzet(data))
      .catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // 2) Yorumlarım sekmesi açılınca yorumları getir
  useEffect(() => {
    if (sekme !== 'yorumlar' || !profil) return
    yorumlariGetir(`${API_URL}/api/users/profiles/${encodeURIComponent(profil.username)}/reviews/`, false)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sekme, profil])

  // 3) Favorilerim sekmesi açılınca favorileri getir
  useEffect(() => {
    if (sekme !== 'favoriler' || !token) return
    fetch(`${API_URL}/api/favorites/?page_size=100`, { headers })
      .then((r) => (girisKontrol(r) && r.ok ? r.json() : null))
      .then((data) => data && setFavoriler(data.results ?? data))
      .catch(() => {})
      .finally(() => setFavorilerYuklendi(true))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sekme])

  function yorumlariGetir(adres, ekle) {
    fetch(adres, { headers })
      .then((r) => (girisKontrol(r) && r.ok ? r.json() : null))
      .then((data) => {
        if (!data) return
        setYorumlar((onceki) => (ekle ? [...onceki, ...data.results] : data.results))
        setYorumSonraki(data.next)
      })
      .catch(() => {})
  }

  function sekmeSec(kod) {
    setAdresParametreleri(kod === 'profil' ? {} : { sekme: kod })
  }

  // Profil bilgilerini kaydet
  function profiliKaydet(e) {
    e.preventDefault()
    setKaydediliyor(true)
    setProfilMesaji(null)

    let govde
    const basliklar = { ...headers }
    if (yeniFoto) {
      govde = new FormData()
      Object.entries(form).forEach(([alan, deger]) => govde.append(alan, deger))
      govde.append('profile_photo', yeniFoto)
    } else {
      basliklar['Content-Type'] = 'application/json'
      govde = JSON.stringify(fotoSilinsin ? { ...form, profile_photo: null } : form)
    }

    fetch(`${API_URL}/api/users/profile/`, { method: 'PATCH', headers: basliklar, body: govde })
      .then(async (r) => {
        if (!girisKontrol(r)) return
        const data = await r.json().catch(() => null)
        if (r.ok) {
          setProfil(data)
          setYeniFoto(null)
          setFotoSilinsin(false)
          setProfilMesaji({ tur: 'basari', metin: 'Bilgilerin kaydedildi.' })
          // Üst menüdeki "Merhaba, ..." yazısı da yeni adı göstersin
          const kayitli = JSON.parse(localStorage.getItem('obumu_user') || '{}')
          localStorage.setItem('obumu_user', JSON.stringify({ ...kayitli, first_name: data.first_name }))
        } else {
          setProfilMesaji({ tur: 'hata', metin: hataYazisi(data) })
        }
      })
      .catch(() => setProfilMesaji({ tur: 'hata', metin: 'Sunucuya ulaşılamadı. Lütfen tekrar dene.' }))
      .finally(() => setKaydediliyor(false))
  }

  // Fotoğraf seç (en çok 5 MB)
  function fotoSec(e) {
    const dosya = e.target.files[0]
    e.target.value = ''
    if (!dosya) return
    if (dosya.size > 5 * 1024 * 1024) {
      setProfilMesaji({ tur: 'hata', metin: 'Fotoğraf en fazla 5 MB olabilir.' })
      return
    }
    setYeniFoto(dosya)
    setFotoSilinsin(false)
  }

  // Şifre değiştir (başarılı olunca yeniden giriş gerekir)
  function sifreDegistir(e) {
    e.preventDefault()
    setSifreMesaji(null)
    if (sifre.yeni !== sifre.yeniTekrar) {
      setSifreMesaji({ tur: 'hata', metin: 'Yeni şifreler birbiriyle aynı değil.' })
      return
    }
    fetch(`${API_URL}/api/users/change-password/`, {
      method: 'POST',
      headers: { ...headers, 'Content-Type': 'application/json' },
      body: JSON.stringify({ old_password: sifre.eski, new_password: sifre.yeni }),
    })
      .then(async (r) => {
        if (!girisKontrol(r)) return
        const data = await r.json().catch(() => null)
        if (r.ok) {
          setSifreMesaji({ tur: 'basari', metin: 'Şifren değişti. Giriş sayfasına yönlendiriliyorsun...' })
          localStorage.removeItem('obumu_token')
          localStorage.removeItem('obumu_user')
          setTimeout(() => navigate('/giris'), 2000)
        } else {
          setSifreMesaji({ tur: 'hata', metin: hataYazisi(data) })
        }
      })
      .catch(() => setSifreMesaji({ tur: 'hata', metin: 'Sunucuya ulaşılamadı. Lütfen tekrar dene.' }))
  }

  // Favorilerden çıkar
  function favoridenCikar(id) {
    fetch(`${API_URL}/api/restaurants/${id}/favorite/`, { method: 'DELETE', headers })
      .then((r) => {
        if (girisKontrol(r) && r.ok) setFavoriler(favoriler.filter((restoran) => restoran.id !== id))
      })
      .catch(() => {})
  }

  function detayaGit(id) {
    fetch(`${API_URL}/api/restaurants/${id}/click/`, { method: 'POST', headers }).catch(() => {})
    navigate(`/restoran/${id}`)
  }

  const gorunenFoto = yeniFoto
    ? URL.createObjectURL(yeniFoto)
    : fotoSilinsin
      ? null
      : profil?.profile_photo
  const gorunenAd = profil ? profil.first_name || profil.username : ''

  return (
    <div className="app">
      {/* ARKA PLAN SÜSLERİ (ana sayfadaki gibi) */}
      <PageDecorations />
      {/* ÜST MENÜ */}
      <Header />

      <main className="profile-page">
        {/* PROFİL KARTI */}
        <section className="profile-card">
          <div className="profile-avatar">
            {profil?.profile_photo ? <img src={profil.profile_photo} alt="" /> : gorunenAd.charAt(0).toUpperCase()}
          </div>
          <div className="profile-info">
            <h1>
              {profil ? `${profil.first_name} ${profil.last_name}`.trim() || profil.username : 'Yükleniyor...'}
            </h1>
            {profil && <p>@{profil.username}</p>}
            {ozet?.date_joined && <small>{tarihYaz(ozet.date_joined, true)} tarihinden beri üye</small>}
          </div>
          {ozet && (
            <div className="profile-stats">
              <div>
                <strong>{ozet.total_reviews}</strong>
                <span>Yorum</span>
              </div>
              <div>
                <strong>
                  {ozet.average_score_given ? Number(ozet.average_score_given).toLocaleString('tr-TR', { maximumFractionDigits: 1 }) : '—'}
                </strong>
                <span>Verdiği ort. puan</span>
              </div>
            </div>
          )}
        </section>

        {/* SEKMELER */}
        <div className="profile-tabs">
          {SEKMELER.map((s) => (
            <button
              key={s.kod}
              className={sekme === s.kod ? 'profile-tab profile-tab-active' : 'profile-tab'}
              onClick={() => sekmeSec(s.kod)}
            >
              {s.etiket}
            </button>
          ))}
        </div>

        <section className="profile-panel">
          {/* PROFİLİM */}
          {sekme === 'profil' && profil && (
            <div className="profile-forms">
              <form className="profile-form" onSubmit={profiliKaydet}>
                <h2>Bilgilerim</h2>

                <div className="profile-photo-row">
                  <div className="profile-avatar profile-avatar-small">
                    {gorunenFoto ? <img src={gorunenFoto} alt="" /> : gorunenAd.charAt(0).toUpperCase()}
                  </div>
                  <label className="profile-photo-button">
                    Fotoğraf seç
                    <input type="file" accept="image/*" onChange={fotoSec} />
                  </label>
                  {(profil.profile_photo || yeniFoto) && !fotoSilinsin && (
                    <button
                      type="button"
                      className="profile-link-button"
                      onClick={() => {
                        setYeniFoto(null)
                        setFotoSilinsin(true)
                      }}
                    >
                      Fotoğrafı kaldır
                    </button>
                  )}
                </div>

                <label>
                  Ad
                  <input value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
                </label>
                <label>
                  Soyad
                  <input value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
                </label>
                <label>
                  Telefon
                  <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
                </label>
                <label>
                  E-posta
                  <input value={profil.email} disabled />
                </label>

                {profilMesaji && <p className={`auth-message ${profilMesaji.tur}`}>{profilMesaji.metin}</p>}
                <button type="submit" className="profile-save" disabled={kaydediliyor}>
                  {kaydediliyor ? 'Kaydediliyor...' : 'Kaydet'}
                </button>
              </form>

              <form className="profile-form" onSubmit={sifreDegistir}>
                <h2>Şifre değiştir</h2>
                <label>
                  Mevcut şifre
                  <input
                    type="password"
                    value={sifre.eski}
                    onChange={(e) => setSifre({ ...sifre, eski: e.target.value })}
                    required
                  />
                </label>
                <label>
                  Yeni şifre (en az 8 karakter)
                  <input
                    type="password"
                    value={sifre.yeni}
                    onChange={(e) => setSifre({ ...sifre, yeni: e.target.value })}
                    minLength={8}
                    required
                  />
                </label>
                <label>
                  Yeni şifre (tekrar)
                  <input
                    type="password"
                    value={sifre.yeniTekrar}
                    onChange={(e) => setSifre({ ...sifre, yeniTekrar: e.target.value })}
                    required
                  />
                </label>
                {sifreMesaji && <p className={`auth-message ${sifreMesaji.tur}`}>{sifreMesaji.metin}</p>}
                <button type="submit" className="profile-save">
                  Şifreyi değiştir
                </button>
              </form>
            </div>
          )}

          {/* YORUMLARIM */}
          {sekme === 'yorumlar' && (
            <div>
              {yorumlar.length === 0 && <p className="profile-empty">Henüz yorum yazmadın.</p>}
              <ul className="profile-review-list">
                {yorumlar.map((yorum) => (
                  <li key={yorum.id} className="profile-review">
                    <div className="profile-review-top">
                      <button onClick={() => detayaGit(yorum.restaurant.id)}>{yorum.restaurant.name}</button>
                      <span>⭐ {Number(yorum.average_score).toLocaleString('tr-TR')}</span>
                    </div>
                    <small>{tarihYaz(yorum.created_at)}</small>
                    <p>{yorum.comment}</p>
                  </li>
                ))}
              </ul>
              {yorumSonraki && (
                <button className="review-more" onClick={() => yorumlariGetir(yorumSonraki, true)}>
                  Daha fazla yorum
                </button>
              )}
            </div>
          )}

          {/* FAVORİLERİM */}
          {sekme === 'favoriler' && (
            <div>
              {favorilerYuklendi && favoriler.length === 0 && (
                <div className="profile-empty-box">
                  <span>🤍</span>
                  <p>Henüz favori restoranın yok.</p>
                  <Link to="/restoranlar" className="all-restaurants-button">
                    Restoranları keşfet
                  </Link>
                </div>
              )}
              {favoriler.length > 0 && <p className="profile-count">{favoriler.length} favori restoran</p>}
              <div className="restaurant-list profile-favorites">
                {favoriler.map((restaurant) => (
                  <div className="restaurant-card" key={restaurant.id}>
                    <div className="restaurant-image">
                      {restaurant.cover_image ? <img src={restaurant.cover_image} alt={restaurant.name} /> : '🍽️'}
                    </div>
                    <h3>{restaurant.name}</h3>
                    <p>📍 {restaurant.district}</p>
                    <p>
                      {restaurant.total_reviews > 0
                        ? `⭐ ${restaurant.average_rating} / 5 (${restaurant.total_reviews} değerlendirme)`
                        : '⭐ Henüz puan yok'}
                    </p>
                    <p className="restaurant-delivery">
                      {restaurant.has_delivery ? 'Paket servisi var' : 'Paket servisi yok'}
                    </p>
                    <span
                      className={
                        restaurant.is_open === null
                          ? 'status-unknown'
                          : restaurant.is_open
                            ? 'status-open'
                            : 'status-closed'
                      }
                    >
                      {restaurant.is_open === null ? 'Saat bilgisi yok' : restaurant.is_open ? 'Açık' : 'Kapalı'}
                    </span>
                    <button className="detail-button" onClick={() => detayaGit(restaurant.id)}>
                      Detayları Gör
                    </button>
                    <button className="favorite-remove" onClick={() => favoridenCikar(restaurant.id)}>
                      Favorilerden çıkar
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>
      </main>

      {/* ALT BİLGİ */}
      <Footer />
    </div>
  )
}

export default ProfilePage