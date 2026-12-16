import { useState } from 'react'
import { useNavigate } from 'react-router-dom'

const API_URL = import.meta.env.VITE_API_URL

// Restoranı favorilere ekleyen / çıkaran kalp düğmesi
function FavoriteButton({ restaurantId, favoriMi, favoriSayisi }) {
  const navigate = useNavigate()
  const [favori, setFavori] = useState(favoriMi)
  const [sayi, setSayi] = useState(favoriSayisi ?? 0)
  const [bekliyor, setBekliyor] = useState(false)

  function degistir() {
    const token = localStorage.getItem('obumu_token')
    if (!token) {
      navigate('/giris')
      return
    }
    setBekliyor(true)
    fetch(`${API_URL}/api/restaurants/${restaurantId}/favorite/`, {
      method: favori ? 'DELETE' : 'PUT',
      headers: { Authorization: `Token ${token}` },
    })
      .then((r) => {
        if (r.status === 401) {
          localStorage.removeItem('obumu_token')
          localStorage.removeItem('obumu_user')
          navigate('/giris')
          return null
        }
        return r.ok ? r.json() : null
      })
      .then((data) => {
        if (!data) return
        setFavori(data.is_favorite)
        setSayi(data.favorites_count)
      })
      .catch(() => {})
      .finally(() => setBekliyor(false))
  }

  return (
    <button
      className={favori ? 'favorite-button favorite-on' : 'favorite-button'}
      onClick={degistir}
      disabled={bekliyor}
    >
      {favori ? '❤️ Favorilerimde' : '🤍 Favorilere ekle'}
      {sayi > 0 && <span>{sayi}</span>}
    </button>
  )
}

export default FavoriteButton