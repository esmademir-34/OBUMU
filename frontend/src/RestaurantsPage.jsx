import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import './App.css'
import Header from './Header.jsx'
import PageDecorations from './PageDecorations.jsx'
import Footer from './Footer.jsx'

const API_URL = import.meta.env.VITE_API_URL

function RestaurantsPage() {
  // BACKEND'DEN GELEN RESTORANLAR
  const [restaurants, setRestaurants] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(false)
  const navigate = useNavigate()

  // FİLTRELER
  const [arama, setArama] = useState('')
  const [sadeceAcik, setSadeceAcik] = useState(false)
  const [sadecePaket, setSadecePaket] = useState(false)

  // Filtreler değişince restoranları yeniden getir (yazarken her harfte değil, 0,3 sn sonra)
  useEffect(() => {
    const parametreler = new URLSearchParams({ page_size: 100 })
    if (arama.trim() !== '') parametreler.set('search', arama.trim())
    if (sadeceAcik) parametreler.set('is_open', 'true')
    if (sadecePaket) parametreler.set('has_delivery', 'true')

    const bekle = setTimeout(() => {
      setLoading(true)
      setError(false)
      fetch(`${API_URL}/api/restaurants/?${parametreler}`)
        .then((response) => {
          if (!response.ok) throw new Error('Sunucu hatası')
          return response.json()
        })
        .then((data) => setRestaurants(data.results))
        .catch(() => setError(true))
        .finally(() => setLoading(false))
    }, 300)
    return () => clearTimeout(bekle)
  }, [arama, sadeceAcik, sadecePaket])

  // DETAY SAYFASINA GİT (giriş gerekmez)
  function detayaGit(id) {
    const token = localStorage.getItem('obumu_token')

    // Tıklamayı istatistik için kaydet
    fetch(`${API_URL}/api/restaurants/${id}/click/`, {
      method: 'POST',
      headers: token ? { Authorization: `Token ${token}` } : {},
    }).catch(() => {})

    navigate(`/restoran/${id}`)
  }

  return (
    <div className="app">
      {/* ARKA PLAN SÜSLERİ (ana sayfadaki gibi) */}
      <PageDecorations />
      {/* ÜST MENÜ */}
      <Header />

      <main>
        {/* TÜM RESTORANLAR */}
        <section className="restaurants-section">
          <h2>Tüm Restoranlar</h2>
          <p>Erdemli'deki tüm restoranları keşfet.</p>
          
          {/* FİLTRELER */}
          <div className="restaurant-filters">
            <input
              type="text"
              placeholder="Restoran adı ara..."
              value={arama}
              onChange={(e) => setArama(e.target.value)}
            />
            <button
              className={sadeceAcik ? 'filter-chip filter-chip-active' : 'filter-chip'}
              onClick={() => setSadeceAcik(!sadeceAcik)}
            >
             🍴 Şu an açık
            </button>
            <button
              className={sadecePaket ? 'filter-chip filter-chip-active' : 'filter-chip'}
              onClick={() => setSadecePaket(!sadecePaket)}
            >
              🛵 Paket servisi var
            </button>
            {/* Herhangi bir filtre açıksa hepsini tek tıkla sıfırla */}
            {(arama || sadeceAcik || sadecePaket) && (
              <button
                className="filter-clear"
                onClick={() => {
                  setArama('')
                  setSadeceAcik(false)
                  setSadecePaket(false)
                }}
              >
                ✕ Filtreleri temizle
              </button>
            )}
          </div>

          {!loading && !error && (
            <p className="restaurants-count">{restaurants.length} restoran listeleniyor</p>
          )}

          {!loading && !error && restaurants.length === 0 && (
            <p className="restaurants-message">Bu filtrelere uyan restoran bulunamadı.</p>
          )}

          {loading && (
            <p className="restaurants-message">
              Restoranlar yükleniyor... İlk açılış 1 dakika kadar sürebilir.
            </p>
          )}
          {error && (
            <p className="restaurants-message">
              Restoranlar şu an yüklenemedi. Lütfen biraz sonra tekrar dene.
            </p>
          )}

          <div className="restaurant-list">
            {restaurants.map((restaurant) => (
              <div className="restaurant-card" key={restaurant.id}>
                <div className="restaurant-image">
                  {restaurant.cover_image ? (
                    <img src={restaurant.cover_image} alt={restaurant.name} />
                  ) : (
                    '🍽️'
                  )}
                </div>
                {restaurant.is_sponsored && (
                  <span className="sponsored-label">Sponsorlu</span>
                )}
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
                  {restaurant.is_open === null
                    ? 'Saat bilgisi yok'
                    : restaurant.is_open
                    ? 'Açık'
                    : 'Kapalı'}
                </span>
                <button className="detail-button" onClick={() => detayaGit(restaurant.id)}>
                  Detayları Gör
                </button>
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

export default RestaurantsPage