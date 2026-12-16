import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import './App.css'
import Header from './Header.jsx'
import PageDecorations from './PageDecorations.jsx'
import Footer from './Footer.jsx'
import './CampaignsPage.css'

const API_URL = import.meta.env.VITE_API_URL

function CampaignsPage() {
  const navigate = useNavigate()
  const [kampanyalar, setKampanyalar] = useState([])
  const [yukleniyor, setYukleniyor] = useState(true)
  const [hata, setHata] = useState(false)

  const token = localStorage.getItem('obumu_token')

  // Aktif kampanyaları getir (giriş yoksa Giriş sayfasına gönder)
  useEffect(() => {
    if (!token) {
      navigate('/giris')
      return
    }
    fetch(`${API_URL}/api/campaigns/`)
      .then((response) => {
        if (!response.ok) throw new Error('Sunucu hatası')
        return response.json()
      })
      .then((data) => setKampanyalar(Array.isArray(data) ? data : data.results ?? []))
      .catch(() => setHata(true))
      .finally(() => setYukleniyor(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Kampanyaya tıklanınca: tıklamayı kaydet ve restoranın detay sayfasına git
  function restoranaGit(id) {
    fetch(`${API_URL}/api/restaurants/${id}/click/`, {
      method: 'POST',
      headers: { Authorization: `Token ${token}` },
    }).catch(() => {})
    navigate(`/restoran/${id}`)
  }

  // Tarihi "20 Aralık" biçiminde yazar
  function tarihYaz(tarih) {
    return new Date(tarih).toLocaleDateString('tr-TR', { day: 'numeric', month: 'long' })
  }

  return (
    <div className="app">
      {/* ARKA PLAN SÜSLERİ (ana sayfadaki gibi) */}
      <PageDecorations />
      {/* ÜST MENÜ */}
      <Header />

      <main className="campaigns-page">
        <Link to="/" className="detail-back">
          ← Ana sayfaya dön
        </Link>

        {/* KAMPANYALAR PANELİ */}
        <section className="campaigns-panel">
          <h1>Kampanyalar</h1>
          <p className="campaigns-intro">Erdemli'deki restoranların güncel fırsatları.</p>

          {yukleniyor && <p className="campaigns-message">Kampanyalar yükleniyor...</p>}

          {hata && (
            <p className="campaigns-message">Kampanyalar şu an yüklenemedi. Lütfen biraz sonra tekrar dene.</p>
          )}

          {!yukleniyor && !hata && kampanyalar.length === 0 && (
            <div className="campaigns-empty">
              <span>🎁</span>
              <p>Şu an kampanya mevcut değil.</p>
            </div>
          )}

          {/* KAMPANYA KARTLARI */}
          <div className="campaigns-grid">
            {kampanyalar.map((kampanya) => (
              <div className="campaign-card" key={kampanya.id} onClick={() => restoranaGit(kampanya.restaurant.id)}>
                <div className="campaign-image">
                  {kampanya.image ? <img src={kampanya.image} alt={kampanya.title} /> : '🎁'}
                </div>
                <div className="campaign-body">
                  <span className="campaign-restaurant">{kampanya.restaurant.name}</span>
                  <h3>{kampanya.title}</h3>
                  {kampanya.description && <p className="campaign-description">{kampanya.description}</p>}
                  <p className="campaign-date">
                    📅 {tarihYaz(kampanya.starts_at)} – {tarihYaz(kampanya.ends_at)}
                  </p>
                  <span className="campaign-link">Restorana git →</span>
                </div>
              </div>
            ))}
          </div>
        </section>
      </main>

      {/* ALT BİLGİ */}
      <Footer />
    </div>
  )
}

export default CampaignsPage