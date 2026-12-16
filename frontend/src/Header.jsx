import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import obumuLogo from './assets/obumu-logo.png'
import './FeedbackPage.css'
import './BusinessPage.css'

const API_URL = import.meta.env.VITE_API_URL

// Giriş yapan kullanıcının bilgisini tarayıcının hafızasından okur
function kayitliKullanici() {
  try {
    return JSON.parse(localStorage.getItem('obumu_user'))
  } catch {
    return null
  }
}

function Header() {
  const navigate = useNavigate()
  const konum = useLocation()
  const [user, setUser] = useState(kayitliKullanici)
  // Bu hesap bir restoranı yönetiyorsa üst menüde "İşletme Paneli" görünür
  const [isletmeMi, setIsletmeMi] = useState(localStorage.getItem('obumu_isletme') === '1')

  useEffect(() => {
    const token = localStorage.getItem('obumu_token')
    if (!token) return
    fetch(`${API_URL}/api/business/restaurants/`, { headers: { Authorization: `Token ${token}` } })
      .then((response) => (response.ok ? response.json() : null))
      .then((data) => {
        if (!Array.isArray(data)) return
        localStorage.setItem('obumu_isletme', data.length > 0 ? '1' : '0')
        setIsletmeMi(data.length > 0)
      })
      .catch(() => {})
  }, [])

  function cikisYap() {
    const token = localStorage.getItem('obumu_token')
    if (token) {
      // Backend'e de "çıkış yaptım" diye haber ver
      fetch(`${API_URL}/api/users/logout/`, {
        method: 'POST',
        headers: { Authorization: `Token ${token}` },
      }).catch(() => {})
    }
    localStorage.removeItem('obumu_token')
    localStorage.removeItem('obumu_user')
    localStorage.removeItem('obumu_isletme')
    setUser(null)
    setIsletmeMi(false)
    navigate('/')
  }

    return (
    <>
    <header className="header">
      <div className="header-logo">
        <Link to="/">
          <img src={obumuLogo} alt="O-BU-MU Logo" />
        </Link>
      </div>

      <nav className="navigation">
        <a href="/#anasayfa">Ana Sayfa</a>
        <Link to="/karsilastirma">Fiyat Karşılaştırması</Link>
        <Link to="/restoranlar">Restoranlar</Link>
        <a href="/#istatistikler">İstatistikler</a>
        <Link to="/kampanyalar">Kampanyalar</Link>
        {user && isletmeMi && (
          <Link to="/isletme" className="nav-business">
            İşletme Paneli
          </Link>
        )}
      </nav>

      <div className="header-buttons">
        {user ? (
          <>
                       <Link to="/profil" className="header-greeting" title="Profilim">
              Merhaba, {user.first_name || user.username} 👋
            </Link>
            <button className="register-button" onClick={cikisYap}>
              Çıkış Yap
            </button>
          </>
        ) : (
          <Link to="/giris" className="register-button">
            Üye Ol / Giriş Yap / Restoran Ekle
          </Link>
        )}
      </div>
        </header>

    {/* SAĞ ALTTA SABİT "SORUN BİLDİR" DÜĞMESİ (her sayfada görünür) */}
    {konum.pathname !== '/sorun-bildir' && (
      <Link
        to={`/sorun-bildir?sayfa=${encodeURIComponent(konum.pathname + konum.search)}`}
        className="feedback-float"
      >
        💬 Sorun bildir
      </Link>
    )}
    </>
  )
}

export default Header
