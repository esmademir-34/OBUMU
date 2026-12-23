
import './App.css'
import Header from './Header.jsx'
import Footer from './Footer.jsx'
import catalBicak from './assets/catal-bicak.png'
import hamburger from './assets/hamburger.png'
import pizza from './assets/pizza.png'
import tavukDoner from './assets/tavuk-doner.png'
import patates from './assets/patates.png'
import kola from './assets/kola.png'
import makarna from './assets/makarna.png'
import solUstCizgi from './assets/sol-ust-cizgi.svg'
import solKenarCizgiNoktalar from './assets/sol-kenar-cizgi-noktalar.svg'
import solAltCizgi from './assets/sol-alt-cizgi-yaprak.png'
import inceUzunCizgi from './assets/ince-uzun-cizgi-noktalar.svg'
import sagTarafCizgi from './assets/sag-taraf-cizgi-yaprak.svg'
import ortaCizgiNoktalar from './assets/orta-cizgi-noktalar.svg'
import sagAltYaprak from './assets/sag-alt-yaprak.png'
import solAltKose from './assets/sol-alt-kose.png'
import { useEffect, useState } from 'react'

const API_URL = import.meta.env.VITE_API_URL
import { Link, useNavigate } from 'react-router-dom'
function App() {
    // BACKEND'DEN GELEN RESTORANLAR
  const [restaurants, setRestaurants] = useState([])
  const [restaurantCount, setRestaurantCount] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(false) 
  const navigate = useNavigate()
  const [arama, setArama] = useState('')
  const [stats, setStats] = useState(null)
  useEffect(() => {
    fetch(`${API_URL}/api/restaurants/?page_size=100`)
      .then((response) => {
        if (!response.ok) throw new Error('Sunucu hatası')
        return response.json()
      })
      .then((data) => {
        setRestaurants(data.results)
        setRestaurantCount(data.count)
      })
      .catch(() => setError(true))
      .finally(() => setLoading(false))
  }, [])

    // SİTE ZİYARETİNİ KAYDET, SONRA İSTATİSTİKLERİ GETİR (giriş gerekmez)
  useEffect(() => {
    let ziyaretciId = localStorage.getItem('obumu_visitor')
    if (!ziyaretciId) {
      ziyaretciId = Date.now().toString(36) + Math.random().toString(36).slice(2, 10)
      localStorage.setItem('obumu_visitor', ziyaretciId)
    }
    fetch(`${API_URL}/api/stats/visit/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ visitor_id: ziyaretciId }),
    })
      .catch(() => {})
      .finally(() => {
        fetch(`${API_URL}/api/stats/`)
          .then((response) => (response.ok ? response.json() : null))
          .then((data) => setStats(data))
          .catch(() => setStats(null))
      })
  }, [])

  // Sayıyı "12.400" biçiminde yazar, bilgi yoksa "—"
  function sayiYaz(sayi) {
    return sayi === null || sayi === undefined ? '—' : Number(sayi).toLocaleString('tr-TR')
  } 
  // ARAMA: sonuç sayfasına git (giriş gerekmez)
  function aramaYap(e) {
    e.preventDefault()
    if (arama.trim() === '') return
    navigate(`/ara?q=${encodeURIComponent(arama.trim())}`)
  } 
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
      <img
  src={solAltKose}
  className="sol-alt-kose-decoration"
  alt=""
/>
      <img
  src={sagAltYaprak}
  className="sag-alt-yaprak-decoration"
  alt=""
/>
      <img
  src={ortaCizgiNoktalar}
  alt=""
  className="orta-cizgi-noktalar-decoration"
/>
      <img
  src={sagTarafCizgi}
  alt=""
  className="sag-taraf-cizgi-decoration"
/>
      <img
  src={inceUzunCizgi}
  alt=""
  className="ince-uzun-cizgi-decoration"
/>
      <img
  src={solAltCizgi}
  alt=""
  className="sol-alt-cizgi-decoration"
/>
      <img
  src={solKenarCizgiNoktalar}
  alt=""
  className="sol-kenar-cizgi-noktalar"
/>
      <img
  src={solUstCizgi}
  alt=""
  className="sol-ust-cizgi-decoration"
/>
      <img
  src={hamburger}
  alt=""
  className="hamburger-decoration"
/>
<img
  src={pizza}
  alt=""
  className="pizza-decoration"
/>
<img
  src={tavukDoner}
  alt=""
  className="tavuk-doner-decoration"
/>
<img
  src={patates}
  alt=""
  className="patates-decoration"
/>
<img
  src={kola}
  alt=""
  className="kola-decoration"
/>
<img
  src={makarna}
  alt=""
  className="makarna-decoration"
/>

      <div className="corner-decoration corner-top">
  <svg className="leaf-branch" viewBox="0 0 200 200">
    <g
      fill="none"
      stroke="#A3AE91"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {/* Ana dal */}
      <path
        d="M35 180
        C15 145 75 85 165 38"
        strokeWidth="2.3"
      />

      {/* 1 - Sol, dolgulu */}
      <path
        d="M39 142 C20 139 11 123 17 108 C35 113 46 128 39 142 Z"
        fill="#A3AE91"
        fillOpacity="0.75"
      />
      <path d="M39 142 Q23 120 17 108" />

      {/* 2 - Sağ, boş */}
      <path d="M62 109 C72 91 92 85 108 94 C98 111 79 119 62 109 Z" />
      <path d="M62 109 Q88 92 108 94" />

      {/* 3 - Sol, boş */}
      <path d="M91 83 C73 75 69 58 80 45 C97 57 102 72 91 83 Z" />
      <path d="M91 83 Q77 62 80 45" />

      {/* 4 - Sağ, dolgulu */}
      <path
        d="M125 62 C135 43 156 39 171 49 C160 67 141 73 125 62 Z"
        fill="#A3AE91"
        fillOpacity="0.75"
      />
      <path d="M125 62 Q153 45 171 49" />

      {/* 5 - Sol, boş */}
      <path d="M151 46 C135 36 135 20 146 9 C162 20 165 36 151 46 Z" />
      <path d="M151 46 Q140 26 146 9" />
    </g>
  </svg>
</div>
      <div className="corner-decoration corner-bottom">
        <svg className="leaf-branch" viewBox="0 0 200 200">
    <g
  fill="none"
  stroke="#A3AE91"
  strokeWidth="2"
  strokeLinecap="round"
  strokeLinejoin="round"
>
  {/* Ana dal - mevcut C kıvrımı */}
  <path
    d="M35 180
    C15 145 75 85 165 38"
    strokeWidth="2.3"
  />

  {/* 1 - Sol, dolgulu */}
  <path
    d="M39 142 C20 139 11 123 17 108
    C35 113 46 128 39 142 Z"
    fill="#A3AE91"
    fillOpacity="0.75"
  />
  <path d="M39 142 Q23 120 17 108" />

  {/* 2 - Sağ, boş */}
  <path
    d="M62 109 C72 91 92 85 108 94
    C98 111 79 119 62 109 Z"
  />
  <path d="M62 109 Q88 92 108 94" />

  {/* 3 - Sol, boş */}
  <path
    d="M91 83 C73 75 69 58 80 45
    C97 57 102 72 91 83 Z"
  />
  <path d="M91 83 Q77 62 80 45" />

  {/* 4 - Sağ, dolgulu */}
  <path
    d="M125 62 C135 43 156 39 171 49
    C160 67 141 73 125 62 Z"
    fill="#A3AE91"
    fillOpacity="0.75"
  />
  <path d="M125 62 Q153 45 171 49" />

  {/* 5 - Sol, boş */}
  <path
    d="M151 46 C135 36 135 20 146 9
    C162 20 165 36 151 46 Z"
  />
  <path d="M151 46 Q140 26 146 9" />
</g>
        </svg>
      </div>


      {/* ÜST MENÜ */}
      <Header />

      <main>
        {/* ANA KARŞILAMA ALANI */}
        <section className="hero" id="anasayfa">
          <p className="hero-label">ERDEMLİ'NİN YEMEK REHBERİ</p>
          <h1>
            Ne yiyeceğine karar ver,
            <br />
            en iyi fiyatı O-BU-MU'da bul!
          </h1>
          <p className="hero-description">
            Erdemli'deki restoranları keşfet,
            menüleri incele ve fiyatları karşılaştır.
          </p>
            <form className="search-area" onSubmit={aramaYap}>
            <input
              type="text"
              placeholder="Restoran veya yemek ara..."
              value={arama}
              onChange={(e) => setArama(e.target.value)}
            />
            <button type="submit">Ara</button>
          </form>
          {/* Telefonda: hamburger arama kutusunun altında sabit durur */}
          <img src={hamburger} alt="" className="phone-deco phone-hamburger" />
        </section>

        {/* FİYAT KARŞILAŞTIRMASI */}
          <section className="comparison-section" id="karsilastirma" onClick={() => navigate('/karsilastirma')}>
          <h2>Fiyat Karşılaştırması <span className="comparison-arrow">→</span></h2>
          <p>Aradığın yemek için farklı restoranların fiyatlarını karşılaştır.</p>
        </section>

        {/* RESTORANLAR */}
        <section className="restaurants-section" id="restoranlar">
          <img
  src={catalBicak}
  className="restaurant-decoration"
  alt=""
/>
          <h2>Restoranları Keşfet</h2>
          <p>Erdemli'deki restoranları incelemeye başla.</p>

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
                  {restaurants.slice(0, 2).map((restaurant) => (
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
                    <div className="all-restaurants">
            <Link to="/restoranlar" className="all-restaurants-button">
              Tüm Restoranları Gör
            </Link>
          </div>
        </section>

               {/* İSTATİSTİKLER */}
        <section className="stats-section" id="istatistikler">
          <h2>O-BU-MU'da Bugüne Kadar</h2>
          <div className="stats-strip">
            <div className="stat-item">
            <strong>{restaurantCount ?? '—'}</strong>
              <span>Restoran</span>
            </div>
            <div className="stat-item">
              <strong>{sayiYaz(stats?.total_registered_users)}</strong>
              <span>Üye</span>
            </div>
            <div className="stat-item">
              <strong>{sayiYaz(stats?.total_site_visits)}</strong>
              <span>O-BU-MU Tıklanması</span>
            </div>
            <div className="stat-item">
              <strong>{sayiYaz(stats?.total_restaurant_clicks)}</strong>
              <span>Restoran Tıklanması</span>
            </div>
          </div>
        </section>

        {/* KAMPANYALAR */}
        <section className="campaigns-section" id="kampanyalar" onClick={() => navigate('/kampanyalar')}>
          <h2>Kampanyalar <span className="campaigns-arrow">→</span></h2>
          <p>Erdemli'deki restoranların güncel fırsatlarını gör.</p>
          {/* Telefonda: döner ve patates Kampanyalar kutusunun yanında sabit durur */}
          <img src={tavukDoner} alt="" className="phone-deco phone-tavuk-doner" />
          <img src={patates} alt="" className="phone-deco phone-patates" />
        </section>
        </main>


      {/* ALT BİLGİ */}
      <Footer />

    </div>
  )
}

export default App
