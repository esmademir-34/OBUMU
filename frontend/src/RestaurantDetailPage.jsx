import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import './App.css'
import Header from './Header.jsx'
import PageDecorations from './PageDecorations.jsx'
import { icecekMi } from './icecek.js'
import Footer from './Footer.jsx'
import './RestaurantDetailPage.css'
import Reviews from './Reviews.jsx'
import FavoriteButton from './FavoriteButton.jsx'

const API_URL = import.meta.env.VITE_API_URL

const GUNLER = ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar']

// Menüyü yemek türlerine göre gruplar: { 'Döner': [...], 'Pide': [...] }
function menuyuGrupla(menu) {
  const gruplar = {}
  for (const urun of menu) {
    const tur = urun.product?.category || 'Diğer'
    if (!gruplar[tur]) gruplar[tur] = []
    gruplar[tur].push(urun)
  }
  return gruplar
}

// Fiyatı "150 ₺" ya da "152,50 ₺" biçiminde yazar
function fiyatYaz(fiyat) {
  const sayi = Number(fiyat)
  const kurus = Number.isInteger(sayi) ? 0 : 2
  return `${sayi.toLocaleString('tr-TR', { minimumFractionDigits: kurus, maximumFractionDigits: 2 })} ₺`
}

function RestaurantDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [restaurant, setRestaurant] = useState(null)
  const [menu, setMenu] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(false)
  useEffect(() => {
    // Detay ve menü herkese açık; giriş yapılmışsa favori bilgisi için token da gönderilir
    const token = localStorage.getItem('obumu_token')
    const headers = token ? { Authorization: `Token ${token}` } : {}

    Promise.all([
      fetch(`${API_URL}/api/restaurants/${id}/`, { headers }),
      fetch(`${API_URL}/api/restaurants/${id}/menu/`, { headers }),
    ])
      .then(async ([detayCevabi, menuCevabi]) => {
        // Oturum süresi dolduysa: oturumu kapat, sayfayı misafir olarak yeniden aç
        if (detayCevabi.status === 401) {
          localStorage.removeItem('obumu_token')
          localStorage.removeItem('obumu_user')
          window.location.reload()
          return
        }
        if (!detayCevabi.ok) throw new Error('Restoran bulunamadı')
        const detay = await detayCevabi.json()
        setRestaurant(detay)
        // Sekme başlığı restoranın adı olsun (Google'da da böyle görünür)
        document.title = `${detay.name} – O-BU-MU`
        if (menuCevabi.ok) setMenu(await menuCevabi.json())
      })
      .catch(() => setError(true))
      .finally(() => setLoading(false))
  }, [id, navigate])

  // Sayfadan çıkınca sekme başlığını eski hâline getir
  useEffect(() => {
    return () => {
      document.title = 'O-BU-MU'
    }
  }, [])

  const menuGruplari = menuyuGrupla(menu)
  return (
    <div className="app">
      {/* ARKA PLAN SÜSLERİ (ana sayfadaki gibi) */}
      <PageDecorations />
      {/* ÜST MENÜ */}
      <Header />

      <main className="detail-page">
        <Link to="/restoranlar" className="detail-back">
          ← Tüm restoranlara dön
        </Link>

        {loading && (
          <p className="restaurants-message">
            Restoran bilgileri yükleniyor... İlk açılış 1 dakika kadar sürebilir.
          </p>
        )}
        {error && (
          <p className="restaurants-message">
            Restoran bilgileri şu an yüklenemedi. Lütfen biraz sonra tekrar dene.
          </p>
        )}

        {restaurant && (
          <>
            {/* ÜST BİLGİ KARTI */}
            <section className="detail-hero">
              <div className="detail-cover">
                {restaurant.cover_image ? (
                  <img src={restaurant.cover_image} alt={restaurant.name} />
                ) : (
                  '🍽️'
                )}
              </div>

              <div className="detail-info">
                {restaurant.is_sponsored && (
                  <span className="sponsored-label">Sponsorlu</span>
                )}
                                <h1>{restaurant.name}</h1>
                <FavoriteButton
                  restaurantId={id}
                  favoriMi={restaurant.is_favorite}
                  favoriSayisi={restaurant.favorites_count}
                />
                <p className="detail-rating">
                  {restaurant.total_reviews > 0
                    ? `⭐ ${restaurant.average_rating} / 5 (${restaurant.total_reviews} değerlendirme)`
                    : '⭐ Henüz puan yok'}
                </p>

                <div className="detail-badges">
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
                      ? 'Şu an açık'
                      : 'Şu an kapalı'}
                  </span>
                  <span className="status-open">
                    {restaurant.has_delivery ? 'Paket servisi var' : 'Paket servisi yok'}
                  </span>
                </div>

                {restaurant.description && (
                  <p className="detail-description">{restaurant.description}</p>
                )}

                <ul className="detail-contact">
                  {restaurant.address && <li>📍 {restaurant.address}</li>}
                  {restaurant.phone && <li>📞 {restaurant.phone}</li>}
                  {restaurant.package_phone && restaurant.package_phone !== restaurant.phone && (
                    <li>🛵 Paket servis: {restaurant.package_phone}</li>
                  )}
                  {restaurant.starting_price !== null && restaurant.starting_price !== undefined && (
                    <li>💰 {fiyatYaz(restaurant.starting_price)}'den başlayan fiyatlar</li>
                  )}
                </ul>
              </div>
            </section>

            {/* ÇALIŞMA SAATLERİ + KONUM */}
            <div className="detail-row">
              <section className="detail-box">
                <h2>Çalışma Saatleri</h2>
                {restaurant.hours.length === 0 ? (
                  <p className="detail-muted">Çalışma saatleri henüz girilmedi.</p>
                ) : (
                  <ul className="detail-hours">
                    {GUNLER.map((gun, index) => {
                      const araliklar = restaurant.hours.filter((h) => h.weekday === index)
                      return (
                        <li key={gun}>
                          <span>{gun}</span>
                          <span>
                            {araliklar.length === 0
                              ? 'Kapalı'
                              : araliklar.map((h) => `${h.opens} – ${h.closes}`).join(', ')}
                          </span>
                        </li>
                      )
                    })}
                  </ul>
                )}
              </section>

              <section className="detail-box">
                <h2>Konum</h2>
                {restaurant.latitude && restaurant.longitude ? (
                  <>
                    <iframe
                      className="detail-map"
                      title={`${restaurant.name} haritası`}
                      src={`https://maps.google.com/maps?q=${restaurant.latitude},${restaurant.longitude}&z=16&output=embed`}
                    />
                    <a
                      className="detail-directions"
                      href={`https://www.google.com/maps/dir/?api=1&destination=${restaurant.latitude},${restaurant.longitude}`}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Yol tarifi al ↗
                    </a>
                  </>
                ) : (
                  <p className="detail-muted">Konum bilgisi henüz girilmedi.</p>
                )}
              </section>
            </div>

            {/* MENÜ */}
            <section className="detail-box detail-menu">
              <h2>Menü</h2>
              {menu.length === 0 ? (
                <p className="detail-muted">Bu restoranın menüsü henüz girilmedi.</p>
              ) : (
                Object.entries(menuGruplari).map(([tur, urunler]) => (
                  <div className="menu-group" key={tur}>
                    <h3>{tur}</h3>
                    <ul>
                      {urunler.map((urun) => (
                        <li key={urun.id} className="menu-item">
                          {urun.image && (
                            <a href={urun.image} target="_blank" rel="noreferrer" className="menu-thumb">
                              <img src={urun.image} alt={urun.name} />
                            </a>
                          )}
                          <div>
                            <strong>{urun.name}</strong>
                            {urun.description && <small>{urun.description}</small>}
                          </div>
                          {/* İçeceklerde "Gramaj belirtilmemiş" yazmasın */}
                          <span className="menu-grams">
                            {urun.grams || !icecekMi(tur) ? urun.grams_display : ''}
                          </span>
                          <span className="menu-price">{fiyatYaz(urun.price)}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))
              )}
            </section>

            {/* FOTOĞRAFLAR */}
            {restaurant.photos && restaurant.photos.length > 0 && (
              <section className="detail-box">
                <h2>Fotoğraflar</h2>
                <div className="detail-gallery">
                  {restaurant.photos.map((foto) => (
                    <img key={foto.id} src={foto.image} alt={foto.caption || restaurant.name} />
                  ))}
                </div>
                           </section>
            )}

            {/* YORUMLAR VE PUANLAR */}
            <Reviews restaurantId={id} />
            </>
          )}
      </main>

      {/* ALT BİLGİ */}
      <Footer />
    </div>
  )
}

export default RestaurantDetailPage
