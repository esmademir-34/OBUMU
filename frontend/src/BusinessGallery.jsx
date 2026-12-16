import { useEffect, useState } from 'react'

const API_URL = import.meta.env.VITE_API_URL
const EN_FAZLA_FOTO = 20
const EN_FAZLA_BOYUT = 5 * 1024 * 1024

function hataYazisi(data) {
  if (!data || typeof data !== 'object') return 'İşlem yapılamadı. Lütfen tekrar dene.'
  const ilk = data.detail ?? Object.values(data)[0]
  return Array.isArray(ilk) ? String(ilk[0]) : String(ilk)
}

// İşletme paneli: fotoğraf galerisi (en fazla 20 fotoğraf)
function BusinessGallery({ restoran, headers, oturumBitti }) {
  const [fotolar, setFotolar] = useState([])
  const [yukleniyor, setYukleniyor] = useState(true)
  const [ekleniyor, setEkleniyor] = useState(false)
  const [mesaj, setMesaj] = useState(null)
  const [aciklamalar, setAciklamalar] = useState({})
  const [silinecek, setSilinecek] = useState(null)

  useEffect(() => {
    fetch(`${API_URL}/api/business/restaurants/${restoran.id}/photos/`, { headers })
      .then(async (r) => {
        if (r.status === 401) return oturumBitti()
        setFotolar(r.ok ? await r.json() : [])
      })
      .catch(() => setMesaj({ tur: 'hata', metin: 'Fotoğraflar yüklenemedi. Lütfen biraz sonra tekrar dene.' }))
      .finally(() => setYukleniyor(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [restoran.id])

  // Birden çok fotoğraf seçilebilir; sırayla yüklenir
  async function fotolarSecildi(e) {
    const dosyalar = Array.from(e.target.files ?? [])
    e.target.value = ''
    if (dosyalar.length === 0) return
    setMesaj(null)

    const bosYer = EN_FAZLA_FOTO - fotolar.length
    if (bosYer <= 0) {
      setMesaj({ tur: 'hata', metin: `Galeride en fazla ${EN_FAZLA_FOTO} fotoğraf olabilir. Yenisini eklemek için önce birini sil.` })
      return
    }

    const buyukler = dosyalar.filter((d) => d.size > EN_FAZLA_BOYUT)
    const uygunlar = dosyalar.filter((d) => d.size <= EN_FAZLA_BOYUT).slice(0, bosYer)

    setEkleniyor(true)
    const eklenenler = []
    let hata = null
    for (const dosya of uygunlar) {
      const fd = new FormData()
      fd.append('image', dosya)
      fd.append('order', String(fotolar.length + eklenenler.length))
      try {
        const r = await fetch(`${API_URL}/api/business/restaurants/${restoran.id}/photos/`, {
          method: 'POST',
          headers,
          body: fd,
        })
        if (r.status === 401) return oturumBitti()
        const data = await r.json().catch(() => null)
        if (!r.ok) {
          hata = hataYazisi(data)
          break
        }
        eklenenler.push(data)
      } catch {
        hata = 'Sunucuya ulaşılamadı. Lütfen biraz sonra tekrar dene.'
        break
      }
    }
    setFotolar((onceki) => [...onceki, ...eklenenler])
    setEkleniyor(false)

    const notlar = []
    if (eklenenler.length > 0) notlar.push(`${eklenenler.length} fotoğraf eklendi.`)
    if (buyukler.length > 0) notlar.push(`${buyukler.length} fotoğraf 5 MB'tan büyük olduğu için eklenmedi.`)
    if (dosyalar.length - buyukler.length > uygunlar.length) notlar.push(`Galeri sınırı (${EN_FAZLA_FOTO}) yüzünden bazıları eklenmedi.`)
    if (hata) notlar.push(hata)
    setMesaj({ tur: hata || eklenenler.length === 0 ? 'hata' : 'ok', metin: notlar.join(' ') })
  }

  async function guncelle(foto, degisiklik, basariMetni) {
    setMesaj(null)
    try {
      const r = await fetch(`${API_URL}/api/business/photos/${foto.id}/`, {
        method: 'PATCH',
        headers: { ...headers, 'Content-Type': 'application/json' },
        body: JSON.stringify(degisiklik),
      })
      if (r.status === 401) return oturumBitti()
      const data = await r.json().catch(() => null)
      if (!r.ok) throw new Error(hataYazisi(data))
      setFotolar((onceki) => onceki.map((f) => (f.id === data.id ? data : f)))
      if (basariMetni) setMesaj({ tur: 'ok', metin: basariMetni })
      return true
    } catch (hata) {
      setMesaj({ tur: 'hata', metin: hata.message })
      return false
    }
  }

  async function aciklamayiKaydet(foto) {
    const tamam = await guncelle(foto, { caption: aciklamalar[foto.id].trim() }, 'Açıklama kaydedildi.')
    if (tamam) {
      const kalan = { ...aciklamalar }
      delete kalan[foto.id]
      setAciklamalar(kalan)
    }
  }

  // Fotoğrafı bir öne / bir arkaya al: iki fotoğrafın sırasını değiştirir
  async function tasi(sira, yon) {
    const hedef = sira + yon
    if (hedef < 0 || hedef >= fotolar.length) return
    const yeni = [...fotolar]
    ;[yeni[sira], yeni[hedef]] = [yeni[hedef], yeni[sira]]
    setFotolar(yeni)
    // Sıraları 0, 1, 2... diye yeniden yaz (sadece sırası değişenleri gönder)
    await Promise.all(yeni.map((f, i) => (f.order === i ? null : guncelle(f, { order: i }))))
  }

  async function sil(foto) {
    setMesaj(null)
    try {
      const r = await fetch(`${API_URL}/api/business/photos/${foto.id}/`, { method: 'DELETE', headers })
      if (r.status === 401) return oturumBitti()
      if (!r.ok) throw new Error('Silinemedi. Lütfen tekrar dene.')
      setFotolar(fotolar.filter((f) => f.id !== foto.id))
      setMesaj({ tur: 'ok', metin: 'Fotoğraf silindi.' })
    } catch (hata) {
      setMesaj({ tur: 'hata', metin: hata.message })
    } finally {
      setSilinecek(null)
    }
  }

  if (yukleniyor) return <p className="business-muted business-menu-loading">Fotoğraflar yükleniyor...</p>

  return (
    <div className="business-gallery">
      <div className="business-gallery-top">
        <p className="business-hint">
          Bu fotoğraflar restoranının sayfasında görünür. En fazla {EN_FAZLA_FOTO} fotoğraf, her biri en fazla 5 MB.
          İlk fotoğraf en başta gösterilir. <strong>{fotolar.length} / {EN_FAZLA_FOTO}</strong>
        </p>
        <label className={fotolar.length >= EN_FAZLA_FOTO || ekleniyor ? 'business-button business-button-disabled' : 'business-button'}>
          {ekleniyor ? 'Yükleniyor...' : '+ Fotoğraf ekle'}
          <input
            type="file"
            accept="image/*"
            multiple
            hidden
            disabled={fotolar.length >= EN_FAZLA_FOTO || ekleniyor}
            onChange={fotolarSecildi}
          />
        </label>
      </div>

      {mesaj && <p className={mesaj.tur === 'ok' ? 'business-success' : 'business-error'}>{mesaj.metin}</p>}

      {fotolar.length === 0 && (
        <p className="business-muted business-menu-empty">Henüz fotoğraf yok. Restoranının, yemeklerinin fotoğraflarını ekle!</p>
      )}

      <div className="business-gallery-grid">
        {fotolar.map((foto, sira) => {
          const yeniAciklama = aciklamalar[foto.id]
          const aciklamaDegisti = yeniAciklama !== undefined && yeniAciklama.trim() !== (foto.caption ?? '')
          return (
            <div key={foto.id} className="business-photo">
              <img src={foto.image} alt={foto.caption || 'Restoran fotoğrafı'} />
              {sira === 0 && <span className="business-photo-first">İlk fotoğraf</span>}

              <div className="business-photo-body">
                <input
                  type="text"
                  maxLength={120}
                  placeholder="Açıklama (isteğe bağlı)"
                  value={yeniAciklama ?? foto.caption ?? ''}
                  onChange={(e) => setAciklamalar({ ...aciklamalar, [foto.id]: e.target.value })}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && aciklamaDegisti) aciklamayiKaydet(foto)
                  }}
                />
                {aciklamaDegisti && (
                  <button type="button" className="business-mini-button" onClick={() => aciklamayiKaydet(foto)}>
                    Kaydet
                  </button>
                )}

                <div className="business-photo-actions">
                  <button type="button" className="business-icon-button" disabled={sira === 0} onClick={() => tasi(sira, -1)} title="Öne al">
                    ←
                  </button>
                  <button
                    type="button"
                    className="business-icon-button"
                    disabled={sira === fotolar.length - 1}
                    onClick={() => tasi(sira, 1)}
                    title="Arkaya al"
                  >
                    →
                  </button>
                  {silinecek === foto.id ? (
                    <>
                      <button type="button" className="business-link-button" onClick={() => sil(foto)}>
                        Evet, sil
                      </button>
                      <button type="button" className="business-link-button business-link-muted" onClick={() => setSilinecek(null)}>
                        Vazgeç
                      </button>
                    </>
                  ) : (
                    <button type="button" className="business-link-button business-link-muted" onClick={() => setSilinecek(foto.id)}>
                      Sil
                    </button>
                  )}
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default BusinessGallery
