import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import './App.css'
import Header from './Header.jsx'
import PageDecorations from './PageDecorations.jsx'
import Footer from './Footer.jsx'
import './SearchPage.css'

const API_URL = import.meta.env.VITE_API_URL

function SearchPage() {
  const navigate = useNavigate()
  const [parametreler] = useSearchParams()
  const aranan = parametreler.get('q') ?? ''

  const [kutu, setKutu] = useState(aranan)
  const [restoranlar, setRestoranlar] = useState([])
  const [yemekler, setYemekler] = useState([])
  const [yukleniyor, setYukleniyor] = useState(true)
  const [hata, setHata] = useState(false)

  const token = localStorage.getItem('obumu_token')
  const headers = token ? { Authorization: `Token ${token}` } : {}

  // Aranan kelime değişince restoranları ve yemekleri birlikte getir
  useEffect(() => {
    setKutu(aranan)
    if (aranan.trim() === '') {
      setRestoranlar([])
      setYemekler([])
      setYukleniyor(false)
      return
    }
    setYukleniyor(true)
    setHata(false)
    const kelime = encodeURIComponent(aranan)

    Promise.all([
      fetch(`${API_URL}/api/restaurants/?search=${kelime}&page_size=100`).then((r) => {
        if (!r.ok) throw new Error('Sunucu hatası')
        return r.json()
      }),
      fetch(`${API_URL}/api/products/?search=${kelime}&in_menu=1`, { headers }).then((r) => {
        if (r.status === 401) {
          // Oturumun süresi dolduysa: oturumu kapat, sayfayı misafir olarak yeniden aç
          localStorage.removeItem('obumu_token')
          localStorage.removeItem('obumu_user')
          window.location.reload()
          return []
        }
        if (!r.ok) throw new Error('Sunucu hatası')
        return r.json()
      }),
    ])
      .then(([restoranVerisi, yemekVerisi]) => {
        setRestoranlar(restoranVerisi.results ?? [])
        setYemekler(Array.isArray(yemekVerisi) ? yemekVerisi : yemekVerisi.results ?? [])
      })
      .catch(() => setHata(true))
      .finally(() => setYukleniyor(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [aranan])

  // Bu sayfadaki arama kutusundan yeniden arama
  function aramaYap(e) {
    e.preventDefault()
    if (kutu.trim() === '') return
    navigate(`/ara?q=${encodeURIComponent(kutu.trim())}`)
  }

  // Restorana tıklanınca: tıklamayı kaydet ve detay sayfasına git
  function restoranaGit(id) {
    fetch(`${API_URL}/api/restaurants/${id}/click/`, { method: 'POST', headers }).catch(() => {})
    navigate(`/restoran/${id}`)
  }

  // Yemeğe tıklanınca: o yemeğin fiyat karşılaştırmasını aç
  function yemegeGit(yemek) {
    navigate(`/karsilastirma?urun=${yemek.id}&ad=${encodeURIComponent(yemek.name)}`)
  }

  const hicSonucYok = !yukleniyor && !hata && aranan && restoranlar.length === 0 && yemekler.length === 0

  return (
    <div className="app">
      {/* ARKA PLAN SÜSLERİ (ana sayfadaki gibi) */}
      <PageDecorations />
      {/* ÜST MENÜ */}
      <Header />

      <main className="search-page">
        <Link to="/" className="detail-back">
          ← Ana sayfaya dön
        </Link>

        {/* ARAMA KUTUSU */}
        <form className="search-area search-page-box" onSubmit={aramaYap}>
          <input
            type="text"
            placeholder="Restoran veya yemek ara..."
            value={kutu}
            onChange={(e) => setKutu(e.target.value)}
          />
          <button type="submit">Ara</button>
        </form>

        {aranan && (
          <h1 className="search-title">
            "{aranan}" için sonuçlar
          </h1>
        )}

        {yukleniyor && <p className="search-message">Aranıyor... İlk arama 1 dakika kadar sürebilir.</p>}

        {hata && <p className="search-message">Arama şu an yapılamadı. Lütfen biraz sonra tekrar dene.</p>}

        {hicSonucYok && (
          <div className="search-empty">
            <span>🔍</span>
            <p>"{aranan}" ile eşleşen restoran ya da yemek bulunamadı.</p>
          </div>
        )}

        {/* RESTORANLAR */}
        {!yukleniyor && restoranlar.length > 0 && (
          <section className="search-group">
            <h2>Restoranlar · {restoranlar.length}</h2>
            <div className="search-restaurants">
              {restoranlar.map((restoran) => (
                <button key={restoran.id} className="search-restaurant" onClick={() => restoranaGit(restoran.id)}>
                  <div className="search-restaurant-image">
                    {restoran.cover_image ? <img src={restoran.cover_image} alt={restoran.name} /> : '🍽️'}
                  </div>
                  <div className="search-restaurant-info">
                    <strong>{restoran.name}</strong>
                    <small>
                      📍 {restoran.district}
                      {restoran.total_reviews > 0 ? ` · ⭐ ${restoran.average_rating}` : ''}
                    </small>
                  </div>
                  <span
                    className={
                      restoran.is_open === null
                        ? 'status-unknown'
                        : restoran.is_open
                          ? 'status-open'
                          : 'status-closed'
                    }
                  >
                    {restoran.is_open === null ? 'Saat bilgisi yok' : restoran.is_open ? 'Açık' : 'Kapalı'}
                  </span>
                </button>
              ))}
            </div>
          </section>
        )}

        {/* YEMEKLER */}
        {!yukleniyor && yemekler.length > 0 && (
          <section className="search-group">
            <h2>Yemekler · {yemekler.length}</h2>
            <p className="search-hint">Bir yemeğe tıkla, restoranlardaki fiyatlarını karşılaştır.</p>
            <div className="search-dishes">
              {yemekler.map((yemek) => (
                <button key={yemek.id} className="search-dish" onClick={() => yemegeGit(yemek)}>
                  {yemek.name}
                  <small>{yemek.category}</small>
                </button>
              ))}
            </div>
          </section>
        )}
      </main>

      {/* ALT BİLGİ */}
      <Footer />
    </div>
  )
}

export default SearchPage