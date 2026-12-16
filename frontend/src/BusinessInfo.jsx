import { useState } from 'react'
import { MapContainer, TileLayer, Marker, useMapEvents } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const API_URL = import.meta.env.VITE_API_URL
const ERDEMLI = [36.6072, 34.3052]

const KONUM_ISARETI = L.divIcon({
  className: 'map-price-wrap',
  html: '<span class="map-price">📍 Restoranın</span>',
  iconSize: null,
})

// Haritaya tıklanınca konumu seç
function TiklaSec({ secildi }) {
  useMapEvents({ click: (e) => secildi([e.latlng.lat, e.latlng.lng]) })
  return null
}

function formdanBaslat(r) {
  return {
    name: r.name ?? '',
    description: r.description ?? '',
    phone: r.phone ?? '',
    package_phone: r.package_phone ?? '',
    address: r.address ?? '',
    has_delivery: Boolean(r.has_delivery),
    delivery_hours: r.delivery_hours ?? '',
  }
}

// İşletme paneli: restoran bilgileri (ad, telefon, adres, konum, paket servisi, kapak fotoğrafı)
function BusinessInfo({ restoran, headers, guncellendi, oturumBitti }) {
  const [form, setForm] = useState(() => formdanBaslat(restoran))
  const [konum, setKonum] = useState(
    restoran.latitude != null && restoran.longitude != null
      ? [Number(restoran.latitude), Number(restoran.longitude)]
      : null
  )
  const [yeniFoto, setYeniFoto] = useState(null)
  const [fotoKaldir, setFotoKaldir] = useState(false)
  const [alanHatalari, setAlanHatalari] = useState({})
  const [mesaj, setMesaj] = useState(null) // { tur: 'ok' | 'hata', metin }
  const [kaydediliyor, setKaydediliyor] = useState(false)

  function degisti(alan, deger) {
    setForm({ ...form, [alan]: deger })
    setAlanHatalari({ ...alanHatalari, [alan]: null })
    setMesaj(null)
  }

  function fotoSecildi(e) {
    const dosya = e.target.files?.[0]
    if (!dosya) return
    if (dosya.size > 5 * 1024 * 1024) {
      setMesaj({ tur: 'hata', metin: 'Fotoğraf en fazla 5 MB olabilir.' })
      return
    }
    setYeniFoto(dosya)
    setFotoKaldir(false)
    setMesaj(null)
  }

  function kaydet(e) {
    e.preventDefault()
    setMesaj(null)
    setKaydediliyor(true)

    const veri = {
      ...form,
      latitude: konum ? Number(konum[0].toFixed(7)) : null,
      longitude: konum ? Number(konum[1].toFixed(7)) : null,
    }

    let istek
    if (yeniFoto) {
      // Fotoğraf varsa form-data ile gönder
      const fd = new FormData()
      for (const [alan, deger] of Object.entries(veri)) {
        if (deger !== null) fd.append(alan, String(deger))
      }
      fd.append('cover_image', yeniFoto)
      istek = { method: 'PATCH', headers, body: fd }
    } else {
      if (fotoKaldir) veri.cover_image = null
      istek = {
        method: 'PATCH',
        headers: { ...headers, 'Content-Type': 'application/json' },
        body: JSON.stringify(veri),
      }
    }

    fetch(`${API_URL}/api/business/restaurants/${restoran.id}/`, istek)
      .then(async (r) => {
        if (r.status === 401) return oturumBitti()
        const data = await r.json().catch(() => null)
        if (r.ok) {
          setYeniFoto(null)
          setFotoKaldir(false)
          setMesaj({ tur: 'ok', metin: 'Kaydedildi. Değişiklikler sitede görünüyor.' })
          guncellendi(data)
        } else if (r.status === 400 && data) {
          const temiz = {}
          for (const [alan, m] of Object.entries(data)) temiz[alan] = Array.isArray(m) ? m[0] : m
          setAlanHatalari(temiz)
          setMesaj({ tur: 'hata', metin: temiz.detail ?? temiz.cover_image ?? 'Lütfen işaretli alanları kontrol et.' })
        } else {
          setMesaj({ tur: 'hata', metin: 'Kaydedilemedi. Lütfen biraz sonra tekrar dene.' })
        }
      })
      .catch(() => setMesaj({ tur: 'hata', metin: 'Sunucuya ulaşılamadı. Lütfen biraz sonra tekrar dene.' }))
      .finally(() => setKaydediliyor(false))
  }

  function alan(ad, etiket, ozellikler = {}) {
    const Kutu = ozellikler.cokSatir ? 'textarea' : 'input'
    return (
      <label className="business-field">
        {etiket}
        <Kutu
          type={ozellikler.tip ?? 'text'}
          placeholder={ozellikler.ornek ?? ''}
          value={form[ad]}
          required={ozellikler.zorunlu}
          onChange={(e) => degisti(ad, e.target.value)}
        />
        {alanHatalari[ad] && <small className="business-field-error">{alanHatalari[ad]}</small>}
      </label>
    )
  }

  const mevcutFoto = fotoKaldir ? null : yeniFoto ? URL.createObjectURL(yeniFoto) : restoran.cover_image

  return (
    <form onSubmit={kaydet}>
      {alan('name', 'Restoranın adı', { zorunlu: true })}
      {alan('description', 'Kısa tanıtım (isteğe bağlı)', {
        cokSatir: true,
        ornek: 'Örneğin: 1998\'den beri Erdemli\'de odun ateşinde döner.',
      })}
      <div className="business-row">
        {alan('phone', 'Telefon', { tip: 'tel', ornek: '0324 ... .. ..' })}
        {alan('package_phone', 'Paket servis telefonu (varsa)', { tip: 'tel', ornek: '0324 ... .. ..' })}
      </div>
      {alan('address', 'Adres', { zorunlu: true })}

      <label className="business-check">
        <input
          type="checkbox"
          checked={form.has_delivery}
          onChange={(e) => degisti('has_delivery', e.target.checked)}
        />
        🛵 Paket servisimiz var
      </label>
      {form.has_delivery &&
        alan('delivery_hours', 'Paket servis saatleri (isteğe bağlı)', { ornek: 'Örneğin: Her gün 11:00 – 22:00' })}

      {/* KONUM */}
      <div className="business-field">
        Haritadaki konum
        <small className="business-hint">
          Haritada restoranının olduğu yere tıkla. Fiyat karşılaştırmasındaki harita ve uzaklıklar buna göre hesaplanır.
        </small>
        <div className="business-map">
          <MapContainer center={konum ?? ERDEMLI} zoom={konum ? 17 : 14} className="business-map-inner">
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> katkıcıları'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            <TiklaSec
              secildi={(yeni) => {
                setKonum(yeni)
                setMesaj(null)
              }}
            />
            {konum && <Marker position={konum} icon={KONUM_ISARETI} />}
          </MapContainer>
        </div>
        <small className="business-hint">
          {konum ? `Seçilen konum: ${konum[0].toFixed(5)}, ${konum[1].toFixed(5)}` : 'Henüz konum seçilmedi.'}
        </small>
      </div>

      {/* KAPAK FOTOĞRAFI */}
      <div className="business-field">
        Kapak fotoğrafı
        <div className="business-cover">
          {mevcutFoto ? <img src={mevcutFoto} alt="Kapak fotoğrafı" /> : <span>🍽️</span>}
          <div className="business-cover-buttons">
            <label className="business-button business-button-outline">
              {mevcutFoto ? 'Fotoğrafı değiştir' : 'Fotoğraf seç'}
              <input type="file" accept="image/*" hidden onChange={fotoSecildi} />
            </label>
            {mevcutFoto && (
              <button
                type="button"
                className="business-link-button"
                onClick={() => {
                  setYeniFoto(null)
                  setFotoKaldir(true)
                  setMesaj(null)
                }}
              >
                Fotoğrafı kaldır
              </button>
            )}
            <small className="business-hint">En fazla 5 MB.</small>
          </div>
        </div>
      </div>

      {mesaj && <p className={mesaj.tur === 'ok' ? 'business-success' : 'business-error'}>{mesaj.metin}</p>}

      <button type="submit" className="business-button" disabled={kaydediliyor}>
        {kaydediliyor ? 'Kaydediliyor...' : 'Değişiklikleri kaydet'}
      </button>
    </form>
  )
}

export default BusinessInfo
