import { useEffect, useMemo, useRef, useState } from 'react'
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import './CompareShowcase.css'
import { icecekMi } from './icecek.js'

const API_URL = import.meta.env.VITE_API_URL

// Erdemli merkezi: konum bilgisi hiç yoksa harita buradan açılır
const ERDEMLI = [36.6072, 34.3052]

// Fiyatı "150 ₺" ya da "152,50 ₺" biçiminde yazar
function fiyatYaz(fiyat) {
  const sayi = Number(fiyat)
  const kurus = Number.isInteger(sayi) ? 0 : 2
  return `${sayi.toLocaleString('tr-TR', { minimumFractionDigits: kurus, maximumFractionDigits: 2 })} ₺`
}

// İki nokta arasındaki kuş uçuşu uzaklık (km)
function uzaklikKm(a, b) {
  const R = 6371
  const rad = (d) => (d * Math.PI) / 180
  const dLat = rad(b[0] - a[0])
  const dLon = rad(b[1] - a[1])
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(rad(a[0])) * Math.cos(rad(b[0])) * Math.sin(dLon / 2) ** 2
  return 2 * R * Math.asin(Math.sqrt(h))
}

// "450 m" ya da "1,2 km"
function uzaklikYaz(km) {
  if (km < 1) return `${Math.round(km * 100) * 10} m`
  return `${km.toLocaleString('tr-TR', { maximumFractionDigits: 1 })} km`
}

// Haritadaki fiyat etiketi (resim dosyası yerine küçük bir HTML kutu)
function fiyatIsareti(metin, enUygun, secili) {
  const sinif = ['map-price', enUygun ? 'map-price-best' : '', secili ? 'map-price-selected' : ''].join(' ')
  return L.divIcon({
    className: 'map-price-wrap',
    html: `<span class="${sinif}">${metin}</span>`,
    iconSize: null,
  })
}

const KONUM_ISARETI = L.divIcon({
  className: 'map-price-wrap',
  html: '<span class="map-me"></span>',
  iconSize: [18, 18],
})

// Harita açılınca bütün işaretler ekrana sığsın
function SigdirHarita({ noktalar }) {
  const map = useMap()
  useEffect(() => {
    if (noktalar.length === 0) return
    if (noktalar.length === 1) {
      map.setView(noktalar[0], 15)
    } else {
      map.fitBounds(noktalar, { padding: [40, 40] })
    }
  }, [map, noktalar])
  return null
}

// Kartta bir restoran seçilince harita oraya kaysın
function SeciliyeGit({ konum }) {
  const map = useMap()
  useEffect(() => {
    if (konum) map.flyTo(konum, Math.max(map.getZoom(), 15), { duration: 0.6 })
  }, [map, konum])
  return null
}

function CompareShowcase({ sonuclar, menuSonuclari = [], enUcuzFiyat, headers, restoranaGit }) {
  const [restoranBilgileri, setRestoranBilgileri] = useState({})
  const [benimKonumum, setBenimKonumum] = useState(null)
  const [konumDurumu, setKonumDurumu] = useState('') // '', 'bekliyor', 'hata'
  const [seciliRestoran, setSeciliRestoran] = useState(null)
  const seritRef = useRef(null)

  // Restoranların konum ve telefonlarını bir kez getir
  useEffect(() => {
    fetch(`${API_URL}/api/restaurants/?page_size=100`, { headers })
      .then((response) => (response.ok ? response.json() : { results: [] }))
      .then((data) => {
        const sozluk = {}
        for (const r of data.results ?? []) sozluk[r.id] = r
        setRestoranBilgileri(sozluk)
      })
      .catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function konumumuKullan() {
    if (!navigator.geolocation) {
      setKonumDurumu('hata')
      return
    }
    setKonumDurumu('bekliyor')
    navigator.geolocation.getCurrentPosition(
      (pozisyon) => {
        setBenimKonumum([pozisyon.coords.latitude, pozisyon.coords.longitude])
        setKonumDurumu('')
      },
      () => setKonumDurumu('hata'),
      { enableHighAccuracy: true, timeout: 10000 }
    )
  }

  // Her satıra restoranın konumunu, telefonunu ve (varsa) uzaklığını ekle
  const kartlar = useMemo(
    () =>
      sonuclar.map((satir) => {
        const bilgi = restoranBilgileri[satir.restaurant.id] ?? {}
        const enlem = Number(bilgi.latitude)
        const boylam = Number(bilgi.longitude)
        const konum = bilgi.latitude != null && bilgi.longitude != null && enlem && boylam ? [enlem, boylam] : null
        return {
          ...satir,
          konum,
          telefon: bilgi.package_phone || bilgi.phone || '',
          adres: bilgi.address || '',
          uzaklik: konum && benimKonumum ? uzaklikKm(benimKonumum, konum) : null,
        }
      }),
    [sonuclar, restoranBilgileri, benimKonumum]
  )

  // Aynı restorandan birden çok seçenek varsa haritada tek etiket: en ucuz fiyatı
  const haritaNoktalari = useMemo(() => {
    const gruplar = {}
    for (const kart of kartlar) {
      if (!kart.konum) continue
      const id = kart.restaurant.id
      if (!gruplar[id] || Number(kart.price) < Number(gruplar[id].price)) {
        gruplar[id] = { ...kart, adet: (gruplar[id]?.adet ?? 0) + 1 }
      } else {
        gruplar[id].adet += 1
      }
    }
    return Object.values(gruplar)
  }, [kartlar])

  const sigdirilacakNoktalar = useMemo(() => {
    const noktalar = haritaNoktalari.map((n) => n.konum)
    if (benimKonumum) noktalar.push(benimKonumum)
    return noktalar
  }, [haritaNoktalari, benimKonumum])

  // Restoranın aynı ürünü menü olarak da sattığı en ucuz fiyat
  const menuFiyatlari = useMemo(() => {
    const sozluk = {}
    for (const m of menuSonuclari) {
      const id = m.restaurant.id
      if (!sozluk[id] || Number(m.price) < Number(sozluk[id].price)) sozluk[id] = m
    }
    return sozluk
  }, [menuSonuclari])

  const seciliKonum = haritaNoktalari.find((n) => n.restaurant.id === seciliRestoran)?.konum ?? null

  function kaydir(yon) {
    const serit = seritRef.current
    if (serit) serit.scrollBy({ left: yon * serit.clientWidth * 0.9, behavior: 'smooth' })
  }

  // Haritada bir etikete basılınca o restoranın kartını göster
  function haritadanSec(id) {
    setSeciliRestoran(id)
    const kart = seritRef.current?.querySelector(`[data-restoran="${id}"]`)
    if (kart) kart.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' })
  }

  function yolTarifiAdresi(kart) {
    const hedef = kart.konum ? kart.konum.join(',') : `${kart.restaurant.name} ${kart.adres || 'Erdemli Mersin'}`
    return `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(hedef)}`
  }

  if (sonuclar.length === 0) return null

  return (
    <div className="showcase">
      {/* KONUM */}
      <div className="showcase-location">
        {benimKonumum ? (
          <span>📍 Uzaklıklar senin konumuna göre hesaplandı.</span>
        ) : (
          <>
            <button className="showcase-location-button" onClick={konumumuKullan}>
              📍 {konumDurumu === 'bekliyor' ? 'Konum alınıyor...' : 'Konumumu kullan'}
            </button>
            <span>
              {konumDurumu === 'hata'
                ? 'Konumuna ulaşamadık. Tarayıcıda konum iznini açıp tekrar deneyebilirsin.'
                : 'Restoranların sana ne kadar uzak olduğunu görmek için.'}
            </span>
          </>
        )}
      </div>

      {/* SAĞA KAYAN KARTLAR */}
      <div className="showcase-strip-wrap">
        <button className="showcase-arrow showcase-arrow-left" onClick={() => kaydir(-1)} aria-label="Sola kaydır">
          ‹
        </button>

        <div className="showcase-strip" ref={seritRef}>
          {kartlar.map((kart, sira) => {
            const enUygun = Number(kart.price) === enUcuzFiyat
            return (
              <article
                key={kart.id}
                data-restoran={kart.restaurant.id}
                className={seciliRestoran === kart.restaurant.id ? 'showcase-card showcase-card-selected' : 'showcase-card'}
                onClick={() => setSeciliRestoran(kart.restaurant.id)}
              >
                {kart.image && <img className="showcase-photo" src={kart.image} alt={kart.name} />}

                <div className="showcase-card-top">
                  <span className="showcase-rank">{sira + 1}</span>
                  {enUygun && <span className="showcase-best">En uygun</span>}
                </div>

                <button
                  className="showcase-name"
                  onClick={(e) => {
                    e.stopPropagation()
                    restoranaGit(kart.restaurant.id)
                  }}
                >
                  {kart.restaurant.name}
                </button>
                <span className="showcase-item">🍽️ {kart.name}</span>
                {kart.description && <small className="showcase-item-desc">{kart.description}</small>}

                <strong className="showcase-price">{fiyatYaz(kart.price)}</strong>

                <div className="showcase-tags">
                  {/* İçeceklerde "Gramaj belirtilmemiş" yazmasın */}
                  {(kart.grams || !icecekMi(kart.product?.category)) && (
                    <span className={kart.grams ? 'showcase-tag' : 'showcase-tag showcase-tag-muted'}>
                      {kart.grams ? `⚖️ ${kart.grams_display}` : 'Gramaj belirtilmemiş'}
                    </span>
                  )}
                  <span className="showcase-tag">
                    {kart.restaurant.total_reviews > 0
                      ? `⭐ ${Number(kart.restaurant.average_rating).toLocaleString('tr-TR', { maximumFractionDigits: 1 })} (${kart.restaurant.total_reviews} yorum)`
                      : '⭐ Henüz puan yok'}
                  </span>
                  {kart.uzaklik !== null && <span className="showcase-tag">📍 {uzaklikYaz(kart.uzaklik)}</span>}
                </div>

                {menuFiyatlari[kart.restaurant.id] && (
                  <span className="showcase-menu-tag" title={menuFiyatlari[kart.restaurant.id].name}>
                    🍱 Menü olarak da var: {fiyatYaz(menuFiyatlari[kart.restaurant.id].price)}
                  </span>
                )}

                <div className="showcase-info">
                  <span>{kart.restaurant.has_delivery ? '🛵 Paket servisi var' : '🛵 Paket servisi yok'}</span>
                  {kart.telefon && (
                    <a href={`tel:${kart.telefon.replace(/\s/g, '')}`} onClick={(e) => e.stopPropagation()}>
                      📞 {kart.telefon}
                    </a>
                  )}
                </div>

                <a
                  className="showcase-directions"
                  href={yolTarifiAdresi(kart)}
                  target="_blank"
                  rel="noreferrer"
                  onClick={(e) => e.stopPropagation()}
                >
                  Yol tarifi al ↗
                </a>
              </article>
            )
          })}
        </div>

        <button className="showcase-arrow showcase-arrow-right" onClick={() => kaydir(1)} aria-label="Sağa kaydır">
          ›
        </button>
      </div>

      {/* HARİTA */}
      <div className="showcase-map">
        {/* Telefonda tek parmakla kaydırırken sayfa haritaya takılmasın: harita iki parmakla yakınlaşır */}
        <MapContainer
          center={ERDEMLI}
          zoom={14}
          scrollWheelZoom={false}
          dragging={!L.Browser.mobile}
          className="showcase-map-inner"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> katkıcıları'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <SigdirHarita noktalar={sigdirilacakNoktalar} />
          <SeciliyeGit konum={seciliKonum} />

          {haritaNoktalari.map((nokta) => (
            <Marker
              key={nokta.restaurant.id}
              position={nokta.konum}
              icon={fiyatIsareti(
                fiyatYaz(nokta.price),
                Number(nokta.price) === enUcuzFiyat,
                seciliRestoran === nokta.restaurant.id
              )}
              zIndexOffset={seciliRestoran === nokta.restaurant.id ? 1000 : 0}
              eventHandlers={{ click: () => haritadanSec(nokta.restaurant.id) }}
            >
              <Popup>
                <strong>{nokta.restaurant.name}</strong>
                <br />
                {nokta.adet > 1 ? `${fiyatYaz(nokta.price)}'den başlayan ${nokta.adet} seçenek` : fiyatYaz(nokta.price)}
                {nokta.uzaklik !== null && (
                  <>
                    <br />
                    📍 {uzaklikYaz(nokta.uzaklik)}
                  </>
                )}
              </Popup>
            </Marker>
          ))}

          {benimKonumum && (
            <Marker position={benimKonumum} icon={KONUM_ISARETI}>
              <Popup>Buradasın</Popup>
            </Marker>
          )}
        </MapContainer>
      </div>
      {haritaNoktalari.length < new Set(kartlar.map((k) => k.restaurant.id)).size && (
        <p className="showcase-note">Konumu girilmemiş restoranlar haritada görünmüyor.</p>
      )}
    </div>
  )
}

export default CompareShowcase
