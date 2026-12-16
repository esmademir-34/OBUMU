import { useEffect, useMemo, useState } from 'react'

const API_URL = import.meta.env.VITE_API_URL

const BOS_URUN = {
  product: '',
  name: '',
  price: '',
  grams: '',
  description: '',
  is_available: true,
}

// Fiyatı "150 ₺" ya da "152,50 ₺" biçiminde yazar
function fiyatYaz(fiyat) {
  const sayi = Number(fiyat)
  const kurus = Number.isInteger(sayi) ? 0 : 2
  return `${sayi.toLocaleString('tr-TR', { minimumFractionDigits: kurus, maximumFractionDigits: 2 })} ₺`
}

// Kutuda gösterilecek fiyat: 150 ya da 152,50
function kutuFiyati(fiyat) {
  const sayi = Number(fiyat)
  return Number.isInteger(sayi) ? String(sayi) : sayi.toFixed(2).replace('.', ',')
}

// "152,50" gibi virgüllü yazılan fiyatı sayıya çevirir
function sayiyaCevir(metin) {
  const sayi = Number(String(metin).replace(',', '.').trim())
  return Number.isFinite(sayi) ? sayi : NaN
}

// Backend'in hata cevabını tek bir yazıya çevirir
function hataYazisi(data) {
  if (!data || typeof data !== 'object') return 'Kaydedilemedi. Lütfen tekrar dene.'
  const ilk = data.detail ?? Object.values(data)[0]
  return Array.isArray(ilk) ? String(ilk[0]) : String(ilk)
}

// İşletme paneli: menü ve fiyatlar
function BusinessMenu({ restoran, headers, oturumBitti }) {
  const [menu, setMenu] = useState([])
  const [kategoriler, setKategoriler] = useState([])
  const [yukleniyor, setYukleniyor] = useState(true)
  const [arama, setArama] = useState('')
  const [mesaj, setMesaj] = useState(null)

  // Ekleme / düzenleme formu
  const [formAcik, setFormAcik] = useState(false)
  const [duzenlenen, setDuzenlenen] = useState(null) // düzenlenen ürünün id'si
  const [form, setForm] = useState(BOS_URUN)
  const [foto, setFoto] = useState(null)
  const [formHatasi, setFormHatasi] = useState('')
  const [kaydediliyor, setKaydediliyor] = useState(false)

  // Satır içinde hızlı fiyat değiştirme ve silme onayı
  const [yeniFiyatlar, setYeniFiyatlar] = useState({})
  const [silinecek, setSilinecek] = useState(null)

  useEffect(() => {
    Promise.all([
      fetch(`${API_URL}/api/business/restaurants/${restoran.id}/menu/`, { headers }),
      fetch(`${API_URL}/api/products/categories/`, { headers }),
    ])
      .then(async ([r1, r2]) => {
        if (r1.status === 401 || r2.status === 401) return oturumBitti()
        setMenu(r1.ok ? await r1.json() : [])
        setKategoriler(r2.ok ? await r2.json() : [])
      })
      .catch(() => setMesaj({ tur: 'hata', metin: 'Menü yüklenemedi. Lütfen biraz sonra tekrar dene.' }))
      .finally(() => setYukleniyor(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [restoran.id])

  // Hangi çeşit hangi yemek türünde?
  const cesidinTuru = useMemo(() => {
    const sozluk = {}
    for (const k of kategoriler) for (const p of k.products ?? []) sozluk[p.id] = k.name
    return sozluk
  }, [kategoriler])

  // Menüyü yemek türlerine göre grupla (aramaya uyanlar)
  const gruplar = useMemo(() => {
    const aranan = arama.trim().toLocaleLowerCase('tr-TR')
    const sonuc = {}
    for (const urun of menu) {
      const ad = `${urun.name || ''} ${urun.product_name}`.toLocaleLowerCase('tr-TR')
      if (aranan && !ad.includes(aranan)) continue
      const tur = cesidinTuru[urun.product] ?? 'Diğer'
      ;(sonuc[tur] ??= []).push(urun)
    }
    return Object.entries(sonuc).sort(([a], [b]) => a.localeCompare(b, 'tr'))
  }, [menu, arama, cesidinTuru])

  function yeniUrunFormu() {
    setDuzenlenen(null)
    setForm(BOS_URUN)
    setFoto(null)
    setFormHatasi('')
    setFormAcik(true)
    setMesaj(null)
  }

  function duzenle(urun) {
    setDuzenlenen(urun.id)
    setForm({
      product: String(urun.product),
      name: urun.name ?? '',
      price: kutuFiyati(urun.price),
      grams: urun.grams ? String(urun.grams) : '',
      description: urun.description ?? '',
      is_available: urun.is_available,
    })
    setFoto(null)
    setFormHatasi('')
    setFormAcik(true)
    setMesaj(null)
    window.scrollTo({ top: document.querySelector('.business-tabs')?.offsetTop ?? 0, behavior: 'smooth' })
  }

  // Bir ürünü kaydet (yeni ya da düzenleme); başarılıysa listeyi günceller
  async function gonder(adres, yontem, veri, dosya) {
    let istek
    if (dosya) {
      const fd = new FormData()
      for (const [alan, deger] of Object.entries(veri)) {
        if (deger !== null && deger !== '') fd.append(alan, String(deger))
      }
      fd.append('image', dosya)
      istek = { method: yontem, headers, body: fd }
    } else {
      istek = { method: yontem, headers: { ...headers, 'Content-Type': 'application/json' }, body: JSON.stringify(veri) }
    }
    const r = await fetch(adres, istek)
    if (r.status === 401) {
      oturumBitti()
      return null
    }
    const data = await r.json().catch(() => null)
    if (!r.ok) throw new Error(hataYazisi(data))
    return data
  }

  async function formuKaydet(e) {
    e.preventDefault()
    setFormHatasi('')
    const fiyat = sayiyaCevir(form.price)
    if (!form.product) return setFormHatasi('Lütfen bir çeşit seç.')
    if (!(fiyat > 0)) return setFormHatasi('Lütfen geçerli bir fiyat yaz. Örneğin: 150 ya da 152,50')
    const gram = form.grams.trim() === '' ? null : Number(form.grams)
    if (gram !== null && !(Number.isInteger(gram) && gram > 0)) return setFormHatasi('Gramaj tam sayı olmalı (örneğin 120).')

    const veri = {
      product: Number(form.product),
      name: form.name.trim(),
      price: fiyat.toFixed(2),
      grams: gram,
      description: form.description.trim(),
      is_available: form.is_available,
    }

    setKaydediliyor(true)
    try {
      const adres = duzenlenen
        ? `${API_URL}/api/business/menu-items/${duzenlenen}/`
        : `${API_URL}/api/business/restaurants/${restoran.id}/menu/`
      const kayit = await gonder(adres, duzenlenen ? 'PATCH' : 'POST', veri, foto)
      if (!kayit) return
      setMenu(duzenlenen ? menu.map((u) => (u.id === kayit.id ? kayit : u)) : [...menu, kayit])
      setFormAcik(false)
      setMesaj({ tur: 'ok', metin: duzenlenen ? 'Ürün güncellendi.' : 'Ürün menüye eklendi.' })
    } catch (hata) {
      setFormHatasi(hata.message)
    } finally {
      setKaydediliyor(false)
    }
  }

  // Satırdaki küçük değişiklikler: fiyat ya da satışta/değil
  async function hizliGuncelle(urun, degisiklik, basariMetni) {
    setMesaj(null)
    try {
      const kayit = await gonder(`${API_URL}/api/business/menu-items/${urun.id}/`, 'PATCH', degisiklik)
      if (!kayit) return
      setMenu((onceki) => onceki.map((u) => (u.id === kayit.id ? kayit : u)))
      setMesaj({ tur: 'ok', metin: basariMetni })
      return true
    } catch (hata) {
      setMesaj({ tur: 'hata', metin: hata.message })
      return false
    }
  }

  async function fiyatiKaydet(urun) {
    const fiyat = sayiyaCevir(yeniFiyatlar[urun.id])
    if (!(fiyat > 0)) {
      setMesaj({ tur: 'hata', metin: 'Lütfen geçerli bir fiyat yaz.' })
      return
    }
    const tamam = await hizliGuncelle(urun, { price: fiyat.toFixed(2) }, `${urun.name || urun.product_name}: yeni fiyat ${fiyatYaz(fiyat)}`)
    if (tamam) {
      const kalan = { ...yeniFiyatlar }
      delete kalan[urun.id]
      setYeniFiyatlar(kalan)
    }
  }

  async function sil(urun) {
    setMesaj(null)
    try {
      const r = await fetch(`${API_URL}/api/business/menu-items/${urun.id}/`, { method: 'DELETE', headers })
      if (r.status === 401) return oturumBitti()
      if (!r.ok) throw new Error('Silinemedi. Lütfen tekrar dene.')
      setMenu(menu.filter((u) => u.id !== urun.id))
      setMesaj({ tur: 'ok', metin: `${urun.name || urun.product_name} menüden silindi.` })
    } catch (hata) {
      setMesaj({ tur: 'hata', metin: hata.message })
    } finally {
      setSilinecek(null)
    }
  }

  if (yukleniyor) return <p className="business-muted business-menu-loading">Menü yükleniyor...</p>

  return (
    <div className="business-menu">
      <div className="business-menu-top">
        <input
          className="business-menu-search"
          type="text"
          placeholder="Menüde ara..."
          value={arama}
          onChange={(e) => setArama(e.target.value)}
        />
        {!formAcik && (
          <button type="button" className="business-button business-menu-add" onClick={yeniUrunFormu}>
            + Yeni ürün ekle
          </button>
        )}
      </div>

      {/* EKLEME / DÜZENLEME FORMU */}
      {formAcik && (
        <form className="business-menu-form" onSubmit={formuKaydet}>
          <h3>{duzenlenen ? 'Ürünü düzenle' : 'Yeni ürün ekle'}</h3>

          <label className="business-field">
            Çeşit
            <select value={form.product} onChange={(e) => setForm({ ...form, product: e.target.value })} required>
              <option value="">Seç...</option>
              {kategoriler.map((k) => (
                <optgroup key={k.id} label={k.name}>
                  {(k.products ?? []).map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </optgroup>
              ))}
            </select>
            <small className="business-hint">
              Fiyat karşılaştırması bu çeşide göre yapılır. Ürününe uyan çeşit yoksa sağ alttaki "Sorun bildir"den bize yaz,
              ekleyelim.
            </small>
          </label>

          <label className="business-field">
            Menüdeki adı (isteğe bağlı)
            <input
              type="text"
              placeholder="Boş bırakırsan çeşidin adı kullanılır. Örneğin: Usta İşi Tavuk Dürüm"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </label>

          <div className="business-row">
            <label className="business-field">
              Fiyat (₺)
              <input
                type="text"
                inputMode="decimal"
                placeholder="Örneğin: 150"
                value={form.price}
                onChange={(e) => setForm({ ...form, price: e.target.value })}
                required
              />
            </label>
            <label className="business-field">
              Gramaj (isteğe bağlı)
              <input
                type="number"
                min="1"
                placeholder="Örneğin: 120"
                value={form.grams}
                onChange={(e) => setForm({ ...form, grams: e.target.value })}
              />
            </label>
          </div>

          <label className="business-field">
            Açıklama (isteğe bağlı)
            <input
              type="text"
              placeholder="Örneğin: Lavaşta, domates ve turşu ile"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </label>

          <label className="business-field">
            Fotoğraf (isteğe bağlı, en fazla 5 MB)
            <input type="file" accept="image/*" onChange={(e) => setFoto(e.target.files?.[0] ?? null)} />
          </label>

          <label className="business-check">
            <input
              type="checkbox"
              checked={form.is_available}
              onChange={(e) => setForm({ ...form, is_available: e.target.checked })}
            />
            Şu an satışta
          </label>

          {formHatasi && <p className="business-error">{formHatasi}</p>}

          <div className="business-menu-form-buttons">
            <button type="submit" className="business-button" disabled={kaydediliyor}>
              {kaydediliyor ? 'Kaydediliyor...' : duzenlenen ? 'Değişiklikleri kaydet' : 'Menüye ekle'}
            </button>
            <button type="button" className="business-link-button" onClick={() => setFormAcik(false)}>
              Vazgeç
            </button>
          </div>
        </form>
      )}

      {mesaj && <p className={mesaj.tur === 'ok' ? 'business-success' : 'business-error'}>{mesaj.metin}</p>}

      {/* MENÜ LİSTESİ */}
      {menu.length === 0 && <p className="business-muted business-menu-empty">Menünde henüz ürün yok. İlk ürününü ekle!</p>}
      {menu.length > 0 && gruplar.length === 0 && <p className="business-muted business-menu-empty">Aradığın ürün menüde yok.</p>}

      {gruplar.map(([tur, urunler]) => (
        <div key={tur} className="business-menu-group">
          <h4>{tur}</h4>
          <ul>
            {urunler.map((urun) => {
              const yeniFiyat = yeniFiyatlar[urun.id]
              const fiyatDegisti = yeniFiyat !== undefined && sayiyaCevir(yeniFiyat) !== Number(urun.price)
              return (
                <li key={urun.id} className={urun.is_available ? 'business-menu-row' : 'business-menu-row business-menu-row-off'}>
                  <div className="business-menu-name">
                    <strong>{urun.name || urun.product_name}</strong>
                    <small>
                      {urun.name && urun.name !== urun.product_name ? `${urun.product_name} · ` : ''}
                      {urun.grams ? `${urun.grams} g` : 'Gramaj yok'}
                      {!urun.is_available && ' · Satışta değil'}
                    </small>
                  </div>

                  <div className="business-menu-price">
                    <input
                      type="text"
                      inputMode="decimal"
                      value={yeniFiyat ?? kutuFiyati(urun.price)}
                      onChange={(e) => setYeniFiyatlar({ ...yeniFiyatlar, [urun.id]: e.target.value })}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' && fiyatDegisti) fiyatiKaydet(urun)
                      }}
                      aria-label="Fiyat"
                    />
                    <span>₺</span>
                    {fiyatDegisti && (
                      <button type="button" className="business-mini-button" onClick={() => fiyatiKaydet(urun)}>
                        Kaydet
                      </button>
                    )}
                  </div>

                  <label className="business-switch" title="Satışta mı?">
                    <input
                      type="checkbox"
                      checked={urun.is_available}
                      onChange={(e) =>
                        hizliGuncelle(
                          urun,
                          { is_available: e.target.checked },
                          e.target.checked ? 'Ürün tekrar satışta.' : 'Ürün "satışta değil" yapıldı; sitede görünmeyecek.'
                        )
                      }
                    />
                    Satışta
                  </label>

                  <div className="business-menu-actions">
                    {silinecek === urun.id ? (
                      <>
                        <span>Silinsin mi?</span>
                        <button type="button" className="business-link-button" onClick={() => sil(urun)}>
                          Evet, sil
                        </button>
                        <button type="button" className="business-link-button business-link-muted" onClick={() => setSilinecek(null)}>
                          Vazgeç
                        </button>
                      </>
                    ) : (
                      <>
                        <button type="button" className="business-link-button" onClick={() => duzenle(urun)}>
                          Düzenle
                        </button>
                        <button type="button" className="business-link-button business-link-muted" onClick={() => setSilinecek(urun.id)}>
                          Sil
                        </button>
                      </>
                    )}
                  </div>
                </li>
              )
            })}
          </ul>
        </div>
      ))}
    </div>
  )
}

export default BusinessMenu
