import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import './App.css'
import Header from './Header.jsx'
import PageDecorations from './PageDecorations.jsx'
import Footer from './Footer.jsx'
import './FeedbackPage.css'

const API_URL = import.meta.env.VITE_API_URL

const KONULAR = [
  { kod: 'bug', etiket: 'Hata / çalışmayan bir şey' },
  { kod: 'suggestion', etiket: 'Öneri' },
  { kod: 'complaint', etiket: 'Şikâyet' },
  { kod: 'other', etiket: 'Diğer' },
]

// Giriş yapan kullanıcının bilgisini okur
function kayitliKullanici() {
  try {
    return JSON.parse(localStorage.getItem('obumu_user'))
  } catch {
    return null
  }
}

function FeedbackPage() {
  const [parametreler] = useSearchParams()
  const geldigiSayfa = parametreler.get('sayfa') ?? ''
  const token = localStorage.getItem('obumu_token')
  const kullanici = kayitliKullanici()

  const [konu, setKonu] = useState('')
  const [mesaj, setMesaj] = useState('')
  const [eposta, setEposta] = useState(kullanici?.email ?? '')
  const [gonderiliyor, setGonderiliyor] = useState(false)
  const [hata, setHata] = useState('')
  const [gonderildi, setGonderildi] = useState(false)

  function gonder(e) {
    e.preventDefault()
    setHata('')
    if (konu === '') {
      setHata('Lütfen bir konu seç.')
      return
    }
    if (mesaj.trim().length < 10) {
      setHata('Lütfen sorunu biraz daha anlat (en az 10 karakter).')
      return
    }

    const basliklar = { 'Content-Type': 'application/json' }
    if (token) basliklar.Authorization = `Token ${token}`

    setGonderiliyor(true)
    fetch(`${API_URL}/api/feedback/`, {
      method: 'POST',
      headers: basliklar,
      body: JSON.stringify({
        category: konu,
        message: mesaj.trim(),
        email: eposta.trim(),
        page_url: geldigiSayfa,
      }),
    })
      .then(async (r) => {
        if (r.ok) {
          setGonderildi(true)
        } else if (r.status === 429) {
          setHata('Kısa sürede çok fazla mesaj gönderildi. Lütfen biraz sonra tekrar dene.')
        } else if (r.status === 400) {
          const data = await r.json().catch(() => null)
          const ilk = data ? Object.values(data)[0] : null
          setHata(Array.isArray(ilk) ? ilk[0] : 'Lütfen bilgileri kontrol et.')
        } else {
          setHata('Mesajın şu an gönderilemedi. Lütfen biraz sonra tekrar dene.')
        }
      })
      .catch(() => setHata('Sunucuya ulaşılamadı. Lütfen biraz sonra tekrar dene.'))
      .finally(() => setGonderiliyor(false))
  }

  return (
    <div className="app">
      {/* ARKA PLAN SÜSLERİ (ana sayfadaki gibi) */}
      <PageDecorations />
      {/* ÜST MENÜ */}
      <Header />

      <main className="feedback-page">
        <Link to={geldigiSayfa || '/'} className="detail-back">
          ← Geri dön
        </Link>

        <section className="feedback-box">
          {gonderildi ? (
            <div className="feedback-thanks">
              <span>🙏</span>
              <h1>Teşekkürler!</h1>
              <p>Mesajın bize ulaştı. Ekibimiz inceleyecek.</p>
              <Link to={geldigiSayfa || '/'} className="feedback-send">
                Siteye geri dön
              </Link>
            </div>
          ) : (
            <form onSubmit={gonder}>
              <h1>Sorun bildir</h1>
              <p className="feedback-intro">
                Sitede bir hata mı gördün, bir önerin ya da şikâyetin mi var? Bize yaz, inceleyelim.
              </p>

              <strong className="feedback-label">Konu</strong>
              <div className="feedback-topics">
                {KONULAR.map((k) => (
                  <button
                    type="button"
                    key={k.kod}
                    className={konu === k.kod ? 'feedback-topic feedback-topic-active' : 'feedback-topic'}
                    onClick={() => {
                      setKonu(k.kod)
                      setHata('')
                    }}
                  >
                    {k.etiket}
                  </button>
                ))}
              </div>

              <label className="feedback-label">
                Mesajın
                <textarea
                  placeholder="Ne oldu? Hangi sayfada, ne yaparken? Ne olmasını beklerdin?"
                  maxLength={2000}
                  value={mesaj}
                  onChange={(e) => setMesaj(e.target.value)}
                />
              </label>
              <small className="feedback-count">{mesaj.length} / 2000</small>

              <label className="feedback-label">
                E-posta {kullanici ? '' : '(isteğe bağlı, sana dönüş yapabilmemiz için)'}
                <input
                  type="email"
                  placeholder="ornek@mail.com"
                  value={eposta}
                  onChange={(e) => setEposta(e.target.value)}
                />
              </label>

              {hata && <p className="feedback-error">{hata}</p>}

              <button type="submit" className="feedback-send" disabled={gonderiliyor}>
                {gonderiliyor ? 'Gönderiliyor...' : 'Gönder'}
              </button>
            </form>
          )}
        </section>
      </main>

      {/* ALT BİLGİ */}
      <Footer />
    </div>
  )
}

export default FeedbackPage