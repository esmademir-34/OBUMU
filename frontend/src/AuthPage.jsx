import { useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import './App.css'
import Header from './Header.jsx'
import PageDecorations from './PageDecorations.jsx'
import Footer from './Footer.jsx'

const API_URL = import.meta.env.VITE_API_URL

// Backend'in gönderdiği hata mesajlarını tek bir yazıya çevirir
function hataMesajiniOku(data) {
  if (!data || typeof data !== 'object') return 'Bir sorun oluştu. Lütfen tekrar dene.'
  const mesajlar = []
  for (const deger of Object.values(data)) {
    if (Array.isArray(deger)) mesajlar.push(...deger)
    else if (typeof deger === 'string') mesajlar.push(deger)
  }
  return mesajlar.length > 0 ? mesajlar.join(' ') : 'Bir sorun oluştu. Lütfen tekrar dene.'
}

function AuthPage() {
  const navigate = useNavigate()
  const [adresParametreleri] = useSearchParams()
  // İşletme panelinden gelindiyse giriş sonrası oraya dönülür
  const [hedef, setHedef] = useState(adresParametreleri.get('sonra') === 'isletme' ? '/isletme' : null)
  const [mode, setMode] = useState(adresParametreleri.get('sekme') === 'isletme' ? 'isletme' : 'giris') // 'giris', 'kayit' ya da 'isletme'
  const [form, setForm] = useState({
    username: '',
    first_name: '',
    last_name: '',
    email: '',
    phone: '',
    password: '',
  })
  const [mesaj, setMesaj] = useState(null) // { tur: 'hata' | 'basari', metin: '...' }
  const [gonderiliyor, setGonderiliyor] = useState(false)
  const [dogrulamaGerekli, setDogrulamaGerekli] = useState(false)

  function alanDegisti(e) {
    setForm({ ...form, [e.target.name]: e.target.value })
  }

  function modDegistir(yeniMod) {
    setMode(yeniMod)
    setMesaj(null)
    setDogrulamaGerekli(false)
    setMesaj(null)
  }

  async function girisYap(e) {
    e.preventDefault()
    setGonderiliyor(true)
    setMesaj(null)
    try {
      const response = await fetch(`${API_URL}/api/users/login/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: form.email, password: form.password }),
      })
      const data = await response.json().catch(() => null)

      if (response.ok) {
        localStorage.setItem('obumu_token', data.token)
        localStorage.setItem('obumu_user', JSON.stringify(data.user))
        navigate(hedef ?? '/')
      } else if (response.status === 401) {
        setMesaj({ tur: 'hata', metin: 'E-posta ya da şifre hatalı.' })
      } else if (response.status === 403) {
        setMesaj({
          tur: 'hata',
          metin: 'Hesabın henüz doğrulanmadı. E-postana gelen bağlantıya tıkla.',
        })
                setDogrulamaGerekli(true)
      } else if (response.status === 429) {
        setMesaj({ tur: 'hata', metin: 'Çok fazla deneme yapıldı. Biraz sonra tekrar dene.' })
      } else {
        setMesaj({ tur: 'hata', metin: hataMesajiniOku(data) })
      }
    } catch {
      setMesaj({ tur: 'hata', metin: 'Sunucuya ulaşılamadı. Biraz sonra tekrar dene.' })
    }
    setGonderiliyor(false)
  }

  async function uyeOl(e) {
    e.preventDefault()
    setGonderiliyor(true)
    setMesaj(null)
    try {
      const response = await fetch(`${API_URL}/api/users/register/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(form),
      })
      const data = await response.json().catch(() => null)

      if (response.status === 201) {
        setMesaj({
          tur: 'basari',
          metin:
            'Kaydın alındı! 🎉 E-posta adresine bir doğrulama bağlantısı gönderdik. Bağlantıya tıkladıktan sonra giriş yapabilirsin.',
        })
        setMode('giris')
        setDogrulamaGerekli(true)
      } else if (response.status === 429) {
        setMesaj({ tur: 'hata', metin: 'Çok fazla deneme yapıldı. Biraz sonra tekrar dene.' })
      } else if (response.status === 503) {
        setMesaj({
          tur: 'hata',
          metin: 'Doğrulama e-postası şu an gönderilemedi. Lütfen biraz sonra tekrar dene.',
        })
      } else {
        setMesaj({ tur: 'hata', metin: hataMesajiniOku(data) })
      }
    } catch {
      setMesaj({ tur: 'hata', metin: 'Sunucuya ulaşılamadı. Biraz sonra tekrar dene.' })
    }
    setGonderiliyor(false)
  }

    // Doğrulama e-postasını tekrar gönder
  async function dogrulamaTekrar() {
    if (form.email.trim() === '') {
      setMesaj({ tur: 'hata', metin: 'Önce e-posta adresini yaz.' })
      return
    }
    setGonderiliyor(true)
    try {
      const response = await fetch(`${API_URL}/api/users/resend-verification/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: form.email }),
      })
      if (response.ok) {
        setMesaj({
          tur: 'basari',
          metin: 'Doğrulama bağlantısı tekrar gönderildi. E-postanı (gerekirse spam klasörünü de) kontrol et.',
        })
      } else if (response.status === 429) {
        setMesaj({ tur: 'hata', metin: 'Çok fazla deneme yapıldı. Biraz sonra tekrar dene.' })
      } else {
        setMesaj({ tur: 'hata', metin: 'E-posta şu an gönderilemedi. Lütfen biraz sonra tekrar dene.' })
      }
    } catch {
      setMesaj({ tur: 'hata', metin: 'Sunucuya ulaşılamadı. Biraz sonra tekrar dene.' })
    }
    setGonderiliyor(false)
  }
  return (
    <div className="app">
      {/* ARKA PLAN SÜSLERİ (ana sayfadaki gibi) */}
      <PageDecorations />
      {/* ÜST MENÜ */}
      <Header />

      <main>
        {/* GİRİŞ YAP / ÜYE OL */}
        <section className="auth-section">
          <div className="auth-tabs">
            <button
              className={mode === 'giris' ? 'auth-tab active' : 'auth-tab'}
              onClick={() => modDegistir('giris')}
            >
              Giriş Yap
            </button>
            <button
              className={mode === 'kayit' ? 'auth-tab active' : 'auth-tab'}
              onClick={() => modDegistir('kayit')}
            >
              Üye Ol
            </button>
            <button
              className={mode === 'isletme' ? 'auth-tab active' : 'auth-tab'}
              onClick={() => modDegistir('isletme')}
            >
              Restoran Ekle
            </button>
          </div>

          {mode === 'isletme' ? (
            <div className="auth-business">
              <h2>Restoranını O-BU-MU'ya ekle</h2>
              <p className="auth-description">
                Restoranın sitede yer alsın; menünü, fiyatlarını ve çalışma saatlerini kendin güncelle. Ücretsizdir.
              </p>
              <ol className="auth-steps">
                <li>Giriş yap ya da yeni bir hesap aç.</li>
                <li>Açılan başvuru formuna restoranının bilgilerini yaz.</li>
                <li>Ekibimiz seni telefonla arayıp onaylayınca üst menüde <strong>İşletme Paneli</strong> açılır.</li>
              </ol>
              <div className="auth-business-buttons">
                <button
                  type="button"
                  className="auth-submit"
                  onClick={() => {
                    setHedef('/isletme')
                    modDegistir('giris')
                  }}
                >
                  Hesabım var, giriş yap
                </button>
                <button
                  type="button"
                  className="auth-submit auth-submit-light"
                  onClick={() => {
                    setHedef('/isletme')
                    modDegistir('kayit')
                  }}
                >
                  Yeni hesap aç
                </button>
              </div>
            </div>
          ) : (
            <>
              <h2>{mode === 'giris' ? 'Tekrar hoş geldin!' : "O-BU-MU'ya katıl"}</h2>
              <p className="auth-description">
                {hedef
                  ? mode === 'giris'
                    ? 'Giriş yapınca restoran başvuru formuna yönlendirileceksin.'
                    : 'Önce üye ol. E-postanı doğrulayıp giriş yapınca restoran başvuru formu açılacak.'
                  : mode === 'giris'
                    ? 'Yorum yazmak, favorilerini kaydetmek ve profilini görmek için giriş yap.'
                    : 'Üye ol, restoranları incele, fiyatları karşılaştır.'}
              </p>
            </>
          )}

          {mesaj && <p className={`auth-message ${mesaj.tur}`}>{mesaj.metin}</p>}
          {dogrulamaGerekli && (
            <button type="button" className="auth-resend" onClick={dogrulamaTekrar} disabled={gonderiliyor}>
              Doğrulama e-postasını tekrar gönder
            </button>
          )}
          {mode === 'isletme' ? null : mode === 'giris' ? (
            <form className="auth-form" onSubmit={girisYap}>
              <label>
                E-posta
                <input type="email" name="email" value={form.email} onChange={alanDegisti} required />
              </label>
              <label>
                Şifre
                <input type="password" name="password" value={form.password} onChange={alanDegisti} required />
              </label>
              <button type="submit" className="auth-submit" disabled={gonderiliyor}>
                {gonderiliyor ? 'Giriş yapılıyor...' : 'Giriş Yap'}
              </button>
            </form>
          ) : (
            <form className="auth-form" onSubmit={uyeOl}>
              <div className="auth-row">
                <label>
                  Ad
                  <input name="first_name" value={form.first_name} onChange={alanDegisti} />
                </label>
                <label>
                  Soyad
                  <input name="last_name" value={form.last_name} onChange={alanDegisti} />
                </label>
              </div>
              <label>
                Kullanıcı adı *
                <input name="username" value={form.username} onChange={alanDegisti} required />
              </label>
              <label>
                E-posta *
                <input type="email" name="email" value={form.email} onChange={alanDegisti} required />
              </label>
              <label>
                Telefon *
                <input type="tel" name="phone" value={form.phone} onChange={alanDegisti} placeholder="05xx xxx xx xx" required />
              </label>
              <label>
                Şifre *
                <input type="password" name="password" value={form.password} onChange={alanDegisti} required />
              </label>
              <button type="submit" className="auth-submit" disabled={gonderiliyor}>
                {gonderiliyor ? 'Kaydediliyor...' : 'Üye Ol'}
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

export default AuthPage
