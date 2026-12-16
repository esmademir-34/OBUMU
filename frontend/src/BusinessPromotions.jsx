import { useEffect, useState } from 'react'

const API_URL = import.meta.env.VITE_API_URL

const KAMPANYA_DURUMLARI = {
  pending: { etiket: 'Onay bekliyor', sinif: 'business-badge-wait' },
  approved: { etiket: 'Onaylandı', sinif: 'business-badge-ok' },
  rejected: { etiket: 'Reddedildi', sinif: 'business-badge-no' },
  removed: { etiket: 'Yönetici kaldırdı', sinif: 'business-badge-no' },
}

const SPONSOR_DURUMLARI = {
  pending: 'İnceleniyor',
  approved: 'Onaylandı',
  rejected: 'Onaylanmadı',
}

function hataYazisi(data) {
  if (!data || typeof data !== 'object') return 'Gönderilemedi. Lütfen tekrar dene.'
  const ilk = data.detail ?? data.non_field_errors ?? Object.values(data)[0]
  return Array.isArray(ilk) ? String(ilk[0]) : String(ilk)
}

function tarihSaatYaz(tarih) {
  return new Date(tarih).toLocaleString('tr-TR', { day: 'numeric', month: 'long', hour: '2-digit', minute: '2-digit' })
}

// <input type="datetime-local"> için "2026-12-16T18:00" biçimi
function kutuTarihi(tarih) {
  const t = new Date(tarih.getTime() - tarih.getTimezoneOffset() * 60000)
  return t.toISOString().slice(0, 16)
}

function bosKampanya() {
  const simdi = new Date()
  simdi.setMinutes(0, 0, 0)
  simdi.setHours(simdi.getHours() + 1)
  const haftaSonra = new Date(simdi.getTime() + 7 * 24 * 60 * 60 * 1000)
  return { title: '', description: '', starts_at: kutuTarihi(simdi), ends_at: kutuTarihi(haftaSonra) }
}

// İşletme paneli: kampanya önerileri ve sponsor başvurusu
function BusinessPromotions({ restoran, headers, oturumBitti }) {
  const [kampanyalar, setKampanyalar] = useState([])
  const [sponsor, setSponsor] = useState({ is_sponsored: false, results: [] })
  const [yukleniyor, setYukleniyor] = useState(true)

  const [formAcik, setFormAcik] = useState(false)
  const [form, setForm] = useState(bosKampanya)
  const [gorsel, setGorsel] = useState(null)
  const [formHatasi, setFormHatasi] = useState('')
  const [gonderiliyor, setGonderiliyor] = useState(false)
  const [mesaj, setMesaj] = useState(null)
  const [geriCekilecek, setGeriCekilecek] = useState(null)

  const [sponsorNotu, setSponsorNotu] = useState('')
  const [sponsorMesaji, setSponsorMesaji] = useState(null)
  const [sponsorGonderiliyor, setSponsorGonderiliyor] = useState(false)

  useEffect(() => {
    Promise.all([
      fetch(`${API_URL}/api/business/restaurants/${restoran.id}/campaigns/`, { headers }),
      fetch(`${API_URL}/api/business/restaurants/${restoran.id}/sponsor-applications/`, { headers }),
    ])
      .then(async ([r1, r2]) => {
        if (r1.status === 401 || r2.status === 401) return oturumBitti()
        const k = r1.ok ? await r1.json() : []
        setKampanyalar(Array.isArray(k) ? k : (k.results ?? []))
        if (r2.ok) setSponsor(await r2.json())
      })
      .catch(() => setMesaj({ tur: 'hata', metin: 'Bilgiler yüklenemedi. Lütfen biraz sonra tekrar dene.' }))
      .finally(() => setYukleniyor(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [restoran.id])

  async function kampanyaGonder(e) {
    e.preventDefault()
    setFormHatasi('')
    if (!form.title.trim()) return setFormHatasi('Lütfen bir başlık yaz.')
    const baslangic = new Date(form.starts_at)
    const bitis = new Date(form.ends_at)
    if (!(bitis > baslangic)) return setFormHatasi('Bitiş, başlangıçtan sonra olmalı.')
    if (bitis <= new Date()) return setFormHatasi('Bitiş tarihi geçmişte olamaz.')
    if (gorsel && gorsel.size > 5 * 1024 * 1024) return setFormHatasi('Görsel en fazla 5 MB olabilir.')

    const fd = new FormData()
    fd.append('title', form.title.trim())
    fd.append('description', form.description.trim())
    fd.append('starts_at', baslangic.toISOString())
    fd.append('ends_at', bitis.toISOString())
    if (gorsel) fd.append('image', gorsel)

    setGonderiliyor(true)
    try {
      const r = await fetch(`${API_URL}/api/business/restaurants/${restoran.id}/campaigns/`, {
        method: 'POST',
        headers,
        body: fd,
      })
      if (r.status === 401) return oturumBitti()
      const data = await r.json().catch(() => null)
      if (!r.ok) throw new Error(hataYazisi(data))
      setKampanyalar([data, ...kampanyalar])
      setFormAcik(false)
      setForm(bosKampanya())
      setGorsel(null)
      setMesaj({ tur: 'ok', metin: 'Kampanyan gönderildi. Ekibimiz onaylayınca Kampanyalar sayfasında görünecek.' })
    } catch (hata) {
      setFormHatasi(hata.message)
    } finally {
      setGonderiliyor(false)
    }
  }

  async function geriCek(kampanya) {
    setMesaj(null)
    try {
      const r = await fetch(`${API_URL}/api/business/campaigns/${kampanya.id}/`, { method: 'DELETE', headers })
      if (r.status === 401) return oturumBitti()
      if (!r.ok) {
        const data = await r.json().catch(() => null)
        throw new Error(hataYazisi(data))
      }
      setKampanyalar(kampanyalar.filter((k) => k.id !== kampanya.id))
      setMesaj({ tur: 'ok', metin: 'Kampanya geri çekildi.' })
    } catch (hata) {
      setMesaj({ tur: 'hata', metin: hata.message })
    } finally {
      setGeriCekilecek(null)
    }
  }

  async function sponsorBasvur() {
    setSponsorMesaji(null)
    setSponsorGonderiliyor(true)
    try {
      const r = await fetch(`${API_URL}/api/business/restaurants/${restoran.id}/sponsor-applications/`, {
        method: 'POST',
        headers: { ...headers, 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: sponsorNotu.trim() }),
      })
      if (r.status === 401) return oturumBitti()
      const data = await r.json().catch(() => null)
      if (!r.ok) throw new Error(hataYazisi(data))
      setSponsor({ ...sponsor, results: [data, ...(sponsor.results ?? [])] })
      setSponsorNotu('')
      setSponsorMesaji({ tur: 'ok', metin: 'Başvurun alındı. Ekibimiz inceleyip sana dönecek.' })
    } catch (hata) {
      setSponsorMesaji({ tur: 'hata', metin: hata.message })
    } finally {
      setSponsorGonderiliyor(false)
    }
  }

  if (yukleniyor) return <p className="business-muted business-menu-loading">Yükleniyor...</p>

  const sponsorBasvurulari = sponsor.results ?? []
  const bekleyenSponsor = sponsorBasvurulari.find((s) => s.status === 'pending')
  const sonSponsor = sponsorBasvurulari[0]

  return (
    <div className="business-promos">
      {/* KAMPANYALAR */}
      <div className="business-promos-head">
        <div>
          <h3>🎉 Kampanyalar</h3>
          <p className="business-hint">
            Önerdiğin kampanya ekibimiz onaylayınca, seçtiğin tarihler arasında Kampanyalar sayfasında görünür.
          </p>
        </div>
        {!formAcik && (
          <button
            type="button"
            className="business-button business-menu-add"
            onClick={() => {
              setFormAcik(true)
              setFormHatasi('')
              setMesaj(null)
            }}
          >
            + Yeni kampanya
          </button>
        )}
      </div>

      {formAcik && (
        <form className="business-menu-form" onSubmit={kampanyaGonder}>
          <h3>Yeni kampanya</h3>
          <label className="business-field">
            Başlık
            <input
              type="text"
              maxLength={120}
              placeholder="Örneğin: Öğrencilere dürümde %20 indirim"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              required
            />
          </label>
          <label className="business-field">
            Açıklama (isteğe bağlı)
            <textarea
              maxLength={1000}
              placeholder="Örneğin: Öğrenci kimliğini göstermen yeterli. Paket serviste geçerli değil."
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </label>
          <div className="business-row">
            <label className="business-field">
              Başlangıç
              <input
                type="datetime-local"
                value={form.starts_at}
                onChange={(e) => setForm({ ...form, starts_at: e.target.value })}
                required
              />
            </label>
            <label className="business-field">
              Bitiş
              <input
                type="datetime-local"
                value={form.ends_at}
                onChange={(e) => setForm({ ...form, ends_at: e.target.value })}
                required
              />
            </label>
          </div>
          <label className="business-field">
            Görsel (isteğe bağlı, en fazla 5 MB)
            <input type="file" accept="image/*" onChange={(e) => setGorsel(e.target.files?.[0] ?? null)} />
          </label>

          {formHatasi && <p className="business-error">{formHatasi}</p>}

          <div className="business-menu-form-buttons">
            <button type="submit" className="business-button" disabled={gonderiliyor}>
              {gonderiliyor ? 'Gönderiliyor...' : 'Onaya gönder'}
            </button>
            <button type="button" className="business-link-button" onClick={() => setFormAcik(false)}>
              Vazgeç
            </button>
          </div>
        </form>
      )}

      {mesaj && <p className={mesaj.tur === 'ok' ? 'business-success' : 'business-error'}>{mesaj.metin}</p>}

      {kampanyalar.length === 0 ? (
        <p className="business-muted business-menu-empty">Henüz kampanya önermedin.</p>
      ) : (
        <ul className="business-campaigns">
          {kampanyalar.map((k) => {
            const durum = KAMPANYA_DURUMLARI[k.status] ?? { etiket: k.status, sinif: '' }
            return (
              <li key={k.id} className="business-campaign">
                {k.image && <img src={k.image} alt="" />}
                <div className="business-campaign-body">
                  <div className="business-campaign-title">
                    <strong>{k.title}</strong>
                    <span className={`business-badge ${durum.sinif}`}>{durum.etiket}</span>
                    {k.is_live && <span className="business-badge business-badge-live">Şu an yayında</span>}
                  </div>
                  <small>
                    {tarihSaatYaz(k.starts_at)} – {tarihSaatYaz(k.ends_at)}
                  </small>
                  {k.description && <p>{k.description}</p>}
                  {k.admin_note && <p className="business-admin-note">Ekibimizin notu: {k.admin_note}</p>}
                </div>
                {k.status === 'pending' && (
                  <div className="business-menu-actions">
                    {geriCekilecek === k.id ? (
                      <>
                        <span>Geri çekilsin mi?</span>
                        <button type="button" className="business-link-button" onClick={() => geriCek(k)}>
                          Evet
                        </button>
                        <button type="button" className="business-link-button business-link-muted" onClick={() => setGeriCekilecek(null)}>
                          Vazgeç
                        </button>
                      </>
                    ) : (
                      <button type="button" className="business-link-button business-link-muted" onClick={() => setGeriCekilecek(k.id)}>
                        Geri çek
                      </button>
                    )}
                  </div>
                )}
              </li>
            )
          })}
        </ul>
      )}

      {/* SPONSORLUK */}
      <div className="business-sponsor">
        <h3>⭐ Sponsor ol</h3>
        <p className="business-hint">
          Sponsor restoranlar sitede "Sponsorlu" etiketiyle gösterilir. Başvuru ücretsizdir; ekibimiz inceleyip sana döner.
        </p>

        {sponsor.is_sponsored ? (
          <p className="business-success">✅ Restoranın şu an sponsor; sitede "Sponsorlu" etiketiyle görünüyor.</p>
        ) : bekleyenSponsor ? (
          <p className="business-muted">⏳ Başvurun inceleniyor ({new Date(bekleyenSponsor.created_at).toLocaleDateString('tr-TR')}).</p>
        ) : (
          <>
            {sonSponsor && (
              <p className="business-muted">
                Son başvurun: {SPONSOR_DURUMLARI[sonSponsor.status] ?? sonSponsor.status}
                {sonSponsor.admin_note ? ` · Ekibimizin notu: ${sonSponsor.admin_note}` : ''}
              </p>
            )}
            <label className="business-field">
              Eklemek istediğin bir not (isteğe bağlı)
              <textarea
                maxLength={1000}
                placeholder="Örneğin: Hafta sonları öne çıkmak istiyoruz."
                value={sponsorNotu}
                onChange={(e) => setSponsorNotu(e.target.value)}
              />
            </label>
            <button type="button" className="business-button" onClick={sponsorBasvur} disabled={sponsorGonderiliyor}>
              {sponsorGonderiliyor ? 'Gönderiliyor...' : 'Sponsor olmak için başvur'}
            </button>
          </>
        )}
        {sponsorMesaji && (
          <p className={sponsorMesaji.tur === 'ok' ? 'business-success' : 'business-error'}>{sponsorMesaji.metin}</p>
        )}
      </div>
    </div>
  )
}

export default BusinessPromotions
