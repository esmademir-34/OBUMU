import { Link } from 'react-router-dom'
import './BusinessPage.css'

// Bütün sayfaların altındaki ortak alt bilgi
function Footer() {
  return (
    <footer className="footer">
      <p>© 2026 O-BU-MU - O Mu Bu Mu?</p>
      <p>Yemek seçmenin kolay yolu.</p>
      <p className="footer-business">
        Restoran sahibi misin? <Link to="/isletme">Restoranını ekle →</Link>
      </p>
    </footer>
  )
}

export default Footer
