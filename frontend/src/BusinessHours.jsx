import { useState } from 'react'

const API_URL = import.meta.env.VITE_API_URL

const GUNLER = ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar']
const EN_FAZLA_ARALIK = 3

// Backend'in listesini gün gün gruplar: [[{opens, closes}], [], ...]
function gunlereAyir(saatler) {
  const gunler = GUNLER.map(() => [])
  for (const s of saatler ?? []) {
    gunler[s.weekday]?.push({ opens: s.opens.slice(0, 5), closes: s.closes.slice(0, 5) })
  }
  return gunler
}

// İşletme paneli: haftalık çalışma saatleri
function BusinessHours({ restoran, headers, guncellendi, oturumBitti }) {
  const [gunler, setGunler] = useState(() => gunlereAyir(restoran.hours))
  const [mesaj, setMesaj] = useState(null)
  const [kaydediliyor, setKaydediliyor] = useState(false)

  function guncelle(yeniGunler) {
    setGunler(yeniGunler)
    setMesaj(null)
  }

  function acikKapali(gun, acik) {
    const yeni = gunler.map((a) => [...a])
    yeni[gun] = acik ? [{ opens: '10:00', closes: '22:00' }] : []
    guncelle(yeni)
  }

  function aralikDegisti(gun, sira, alan, deger) {
    const yeni = gunler.map((a) => a.map((x) => ({ ...x })))
    yeni[gun][sira][alan] = deger
    guncelle(yeni)
  }

  function aralikEkle(gun) {
    const yeni = gunler.map((a) => [...a])
    yeni[gun] = [...yeni[gun], { opens: '17:00', closes: '23:00' }]
    guncelle(yeni)
  }

  function aralikSil(gun, sira) {
    const yeni = gunler.map((a) => [...a])
    yeni[gun] = yeni[gun].filter((_, i) => i !== sira)
    guncelle(yeni)
  }

  // Bir günün saatlerini bütün haftaya kopyala
  function herGuneUygula(gun) {
    guncelle(GUNLER.map(() => gunler[gun].map((x) => ({ ...x }))))
  }

  function kaydet() {
    setMesaj(null)
    const liste = []
    gunler.forEach((araliklar, gun) => {
      for (const a of araliklar) liste.push({ weekday: gun, opens: a.opens, closes: a.closes })
    })
    if (liste.some((a) => !a.opens || !a.closes)) {
      setMesaj({ tur: 'hata', metin: 'Lütfen bütün açılış ve kapanış saatlerini doldur.' })
      return
    }

    setKaydediliyor(true)
    fetch(`${API_URL}/api/business/restaurants/${restoran.id}/hours/`, {
      method: 'PUT',
      headers: { ...headers, 'Content-Type': 'application/json' },
      body: JSON.stringify({ hours: liste }),
    })
      .then(async (r) => {
        if (r.status === 401) return oturumBitti()
        const data = await r.json().catch(() => null)
        if (r.ok) {
          setGunler(gunlereAyir(data.hours))
          setMesaj({ tur: 'ok', metin: 'Çalışma saatleri kaydedildi.' })
          guncellendi({ ...restoran, hours: data.hours })
        } else if (r.status === 400 && data) {
          const ilk = data.hours ?? data.detail ?? Object.values(data)[0]
          setMesaj({ tur: 'hata', metin: Array.isArray(ilk) ? String(ilk[0]) : String(ilk) })
        } else {
          setMesaj({ tur: 'hata', metin: 'Kaydedilemedi. Lütfen biraz sonra tekrar dene.' })
        }
      })
      .catch(() => setMesaj({ tur: 'hata', metin: 'Sunucuya ulaşılamadı. Lütfen biraz sonra tekrar dene.' }))
      .finally(() => setKaydediliyor(false))
  }

  return (
    <div>
      <p className="business-hint business-hours-help">
        Kapanış saati açılıştan önceyse (örneğin 18:00 – 02:00) gece yarısını geçtiği anlaşılır. Öğle arası veren
        restoranlar bir güne en fazla {EN_FAZLA_ARALIK} aralık ekleyebilir.
      </p>

      <ul className="business-hours">
        {GUNLER.map((ad, gun) => {
          const acik = gunler[gun].length > 0
          return (
            <li key={ad} className={acik ? 'business-day' : 'business-day business-day-closed'}>
              <strong className="business-day-name">{ad}</strong>

              <label className="business-switch">
                <input type="checkbox" checked={acik} onChange={(e) => acikKapali(gun, e.target.checked)} />
                {acik ? 'Açık' : 'Kapalı'}
              </label>

              <div className="business-ranges">
                {gunler[gun].map((a, sira) => (
                  <div key={sira} className="business-range">
                    <input type="time" value={a.opens} onChange={(e) => aralikDegisti(gun, sira, 'opens', e.target.value)} />
                    <span>–</span>
                    <input type="time" value={a.closes} onChange={(e) => aralikDegisti(gun, sira, 'closes', e.target.value)} />
                    {gunler[gun].length > 1 && (
                      <button type="button" className="business-icon-button" onClick={() => aralikSil(gun, sira)} title="Aralığı sil">
                        ✕
                      </button>
                    )}
                  </div>
                ))}
              </div>

              <div className="business-day-actions">
                {acik && gunler[gun].length < EN_FAZLA_ARALIK && (
                  <button type="button" className="business-link-button" onClick={() => aralikEkle(gun)}>
                    + Aralık ekle
                  </button>
                )}
                {acik && (
                  <button type="button" className="business-link-button" onClick={() => herGuneUygula(gun)}>
                    Her güne uygula
                  </button>
                )}
              </div>
            </li>
          )
        })}
      </ul>

      {mesaj && <p className={mesaj.tur === 'ok' ? 'business-success' : 'business-error'}>{mesaj.metin}</p>}

      <button type="button" className="business-button" onClick={kaydet} disabled={kaydediliyor}>
        {kaydediliyor ? 'Kaydediliyor...' : 'Saatleri kaydet'}
      </button>
    </div>
  )
}

export default BusinessHours
