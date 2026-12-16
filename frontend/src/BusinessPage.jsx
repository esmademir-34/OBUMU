import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import './App.css'
import Header from './Header.jsx'
import PageDecorations from './PageDecorations.jsx'
import Footer from './Footer.jsx'
import BusinessInfo from './BusinessInfo.jsx'
import BusinessHours from './BusinessHours.jsx'
import BusinessMenu from './BusinessMenu.jsx'
import BusinessGallery from './BusinessGallery.jsx'
import BusinessPromotions from './BusinessPromotions.jsx'
import './BusinessPage.css'

const API_URL = import.meta.env.VITE_API_URL

// Giriş yapan kullanıcının bilgisini okur
function kayitliKullanici() {
  try {
    return JSON.parse(localStorage.getItem('obumu_user'))
  } catch {
    return null
  }
}

function tarihYaz(tarih) {
  return new Date(tarih).toLocaleDateString('tr-TR', { day: 'numeric', month: 'long', year: 'numeric' })
}

const SEKMELER = [
  { kod: 'bilgiler', etiket: '🏪 Restoran bilgileri' },
  { kod: 'saatler', etiket: '🕒 Çalışma saatleri' },
  { kod: 'menu', etiket: '🍽️ Menü ve fiyatlar' },
  { kod: 'foto', etiket: '📷 Fotoğraflar' },
  { kod: 'kampanya', etiket: '🎉 Kampanya ve sponsorluk' },
]

const BOS_FORM = {
  restaurant_name: '',
  contact_first_name: '',
  contact_last_name: '',
  phone: '',
  email: '',
  address: '',
  description: '',
}

function BusinessPage() {
  const navigate = useNavigate()
  const token = localStorage.getItem('obumu_token')
  const kullanici = kayitliKullanici()

  const [yukleniyor, setYukleniyor] = useState(true)
  const [restoranlar, setRestoranlar] = useState([])
  const [seciliId, setSeciliId] = useState(null)
  const [sekme, setSekme] = useState('bilgiler')
  const [sonBasvuru, setSonBasvuru] = useState(null)
  const [yeniBasvuru, setYeniBasvuru] = useState(false)
  const [form, setForm] = useState({
    ...BOS_FORM,
    contact_first_name: kullanici?.first_name ?? '',
    contact_last_name: kullanici?.last_name ?? '',
    email: kullanici?.email ?? '',
  })
  const [alanHatalari, setAlanHatalari] = useState({})
  const [hata, setHata] = useState('')
  const [gonderiliyor, setGonderiliyor] = useState(false)

  const headers = { Authorization: `Token ${token}` }

  function cikisaGonder() {
    localStorage.removeItem('obumu_token')
    localStorage.removeItem('obumu_user')
    navigate('/giris?sonra=isletme')
  }

  // Açılışta: bu hesap işletme hesabı mı, değilse başvurusu var mı?
  useEffect(() => {
    if (!token) {
      navigate('/giris?sekme=isletme&sonra=isletme')
      return
    }
    Promise.all([
      fetch(`${API_URL}/api/business/restaurants/`, { headers }),
      fetch(`${API_URL}/api/business/applications/`, { headers }),
    ])
      .then(async ([r1, r2]) => {
        if (r1.status === 401 || r2.status === 401) {
          cikisaGonder()
          return
        }
        const benimRestoranlarim = r1.ok ? await r1.json() : []
        const basvurular = r2.ok ? await r2.json() : []
        setRestoranlar(benimRestoranlarim)
        localStorage.setItem('obumu_isletme', benimRestoranlarim.length > 0 ? '1' : '0')
        const sirali = [...basvurular].sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
        setSonBasvuru(sirali[0] ?? null)
      })
      .catch(() => setHata('Bilgiler yüklenemedi. Lütfen biraz sonra tekrar dene.'))
      .finally(() => setYukleniyor(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function alanDegisti(alan, deger) {
    setForm({ ...form, [alan]: deger })
    setAlanHatalari({ ...alanHatalari, [alan]: null })
  }

  function basvur(e) {
    e.preventDefault()
    setHata('')
    setGonderiliyor(true)
    fetch(`${API_URL}/api/business/applications/`, {
      method: 'POST',
      headers: { ...headers, 'Content-Type': 'application/json' },
      body: JSON.stringify(form),
    })
      .then(async (r) => {
        if (r.status === 401) return cikisaGonder()
        const data = await r.json().catch(() => null)
        if (r.ok) {
          setSonBasvuru(data)
          setYeniBasvuru(false)
        } else if (r.status === 400 && data) {
          const { detail, ...alanlar } = data
          const temiz = {}
          for (const [alan, mesaj] of Object.entries(alanlar)) temiz[alan] = Array.isArray(mesaj) ? mesaj[0] : mesaj
          setAlanHatalari(temiz)
          setHata(detail ?? 'Lütfen işaretli alanları kontrol et.')
        } else {
          setHata('Başvurun şu an gönderilemedi. Lütfen biraz sonra tekrar dene.')
        }
      })
      .catch(() => setHata('Sunucuya ulaşılamadı. Lütfen biraz sonra tekrar dene.'))
      .finally(() => setGonderiliyor(false))
  }

  // Bir form satırı (etiket + kutu + varsa hata)
  function alan(ad, etiket, ozellikler = {}) {
    const Kutu = ozellikler.cokSatir ? 'textarea' : 'input'
    return (
      <label className="business-field">
        {etiket}
        <Kutu
          type={ozellikler.tip ?? 'text'}
          placeholder={ozellikler.ornek ?? ''}
          value={form[ad]}
          required={!ozellikler.istegeBagli}
          maxLength={ozellikler.enFazla}
          onChange={(e) => alanDegisti(ad, e.target.value)}
        />
        {alanHatalari[ad] && <small className="business-field-error">{alanHatalari[ad]}</small>}
      </label>
    )
  }

  function icerik() {
    if (yukleniyor) return <p className="business-muted">Yükleniyor...</p>

    // 1) İşletme hesabı: panel
    if (restoranlar.length > 0) {
      const r = restoranlar.find((x) => x.id === seciliId) ?? restoranlar[0]
      // Bir bölüm kaydedilince restoranın güncel hâlini sakla
      const guncellendi = (yeni) => setRestoranlar(restoranlar.map((x) => (x.id === yeni.id ? { ...x, ...yeni } : x)))
      return (
        <>
          <h1>İşletme Paneli</h1>
          <p className="business-intro">Yaptığın değişiklikler kaydedince sitede hemen görünür.</p>

          {restoranlar.length > 1 && (
            <select className="business-select" value={r.id} onChange={(e) => setSeciliId(Number(e.target.value))}>
              {restoranlar.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.name}
                </option>
              ))}
            </select>
          )}

          <div className="business-restaurant">
            <div>
              <h2>{r.name}</h2>
              <p>📍 {r.address || 'Adres girilmemiş'}</p>
              <p>📞 {r.phone || 'Telefon girilmemiş'}</p>
            </div>
            <Link to={`/restoran/${r.id}`} className="business-button business-button-light">
              Sitede gör →
            </Link>
          </div>

          <div className="business-tabs">
            {SEKMELER.map((s) => (
              <button
                key={s.kod}
                type="button"
                disabled={s.yakinda}
                className={sekme === s.kod ? 'business-tab business-tab-active' : 'business-tab'}
                onClick={() => setSekme(s.kod)}
              >
                {s.etiket}
                {s.yakinda && <small> · yakında</small>}
              </button>
            ))}
          </div>

          <div className="business-tab-panel">
            {sekme === 'bilgiler' && (
              <BusinessInfo key={r.id} restoran={r} headers={headers} guncellendi={guncellendi} oturumBitti={cikisaGonder} />
            )}
            {sekme === 'menu' && <BusinessMenu key={r.id} restoran={r} headers={headers} oturumBitti={cikisaGonder} />}
            {sekme === 'foto' && <BusinessGallery key={r.id} restoran={r} headers={headers} oturumBitti={cikisaGonder} />}
            {sekme === 'kampanya' && (
              <BusinessPromotions key={r.id} restoran={r} headers={headers} oturumBitti={cikisaGonder} />
            )}
            {sekme === 'saatler' && (
              <BusinessHours key={r.id} restoran={r} headers={headers} guncellendi={guncellendi} oturumBitti={cikisaGonder} />
            )}
          </div>
        </>
      )
    }

    // 2) Bekleyen başvuru
    if (sonBasvuru?.status === 'pending' && !yeniBasvuru) {
      return (
        <div className="business-status">
          <span>⏳</span>
          <h1>Başvurun inceleniyor</h1>
          <p>
            <strong>{sonBasvuru.restaurant_name}</strong> için başvurun {tarihYaz(sonBasvuru.created_at)} tarihinde
            alındı.
          </p>
          <p className="business-muted">
            Ekibimiz bilgileri doğrulamak için <strong>{sonBasvuru.phone}</strong> numarasından seni arayacak. Onaylanınca
            üst menüde <strong>İşletme Paneli</strong> görünecek.
          </p>
        </div>
      )
    }

    // 3) Başvuru formu (ilk kez ya da reddedildikten sonra)
    return (
      <form onSubmit={basvur}>
        <h1>Restoranını O-BU-MU'ya ekle</h1>
        <p className="business-intro">
          Restoranın sitede yer alsın, menünü ve fiyatlarını kendin güncelle. Başvurunu aldıktan sonra ekibimiz seni
          telefonla arayıp doğrulayacak. Ücretsizdir.
        </p>

        {sonBasvuru?.status === 'rejected' && (
          <p className="business-warning">
            <strong>{sonBasvuru.restaurant_name}</strong> için önceki başvurun onaylanmadı. Bilgileri kontrol edip tekrar
            başvurabilirsin.
          </p>
        )}

        {alan('restaurant_name', 'Restoranın adı', { ornek: 'Örneğin: Hatipoğlu Şef Döner' })}
        <div className="business-row">
          {alan('contact_first_name', 'Adın')}
          {alan('contact_last_name', 'Soyadın')}
        </div>
        <div className="business-row">
          {alan('phone', 'Telefon', { tip: 'tel', ornek: '0324 ... .. ..' })}
          {alan('email', 'E-posta', { tip: 'email', ornek: 'ornek@mail.com' })}
        </div>
        {alan('address', 'Restoranın adresi', { ornek: 'Mahalle, cadde, numara, Erdemli / Mersin' })}
        {alan('description', 'Eklemek istediğin bir not (isteğe bağlı)', {
          cokSatir: true,
          istegeBagli: true,
          ornek: 'Örneğin: restoran sitede zaten var, sahibi benim.',
        })}

        {hata && <p className="business-error">{hata}</p>}

        <button type="submit" className="business-button" disabled={gonderiliyor}>
          {gonderiliyor ? 'Gönderiliyor...' : 'Başvuruyu gönder'}
        </button>
      </form>
    )
  }

  return (
    <div className="app">
      {/* ARKA PLAN SÜSLERİ (ana sayfadaki gibi) */}
      <PageDecorations />
      {/* ÜST MENÜ */}
      <Header />

      <main className="business-page">
        <Link to="/" className="detail-back">
          ← Ana sayfaya dön
        </Link>

        <section className="business-box">
          {icerik()}
        </section>
      </main>

      {/* ALT BİLGİ */}
      <Footer />
    </div>
  )
}

export default BusinessPage
