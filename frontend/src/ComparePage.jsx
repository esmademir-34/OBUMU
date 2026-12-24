import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import './App.css'
import Header from './Header.jsx'
import PageDecorations from './PageDecorations.jsx'
import Footer from './Footer.jsx'
import './ComparePage.css'
import CompareShowcase from './CompareShowcase.jsx'
import { icecekMi } from './icecek.js'

const API_URL = import.meta.env.VITE_API_URL

const GRAMAJLAR = [
  { deger: '', etiket: 'Tüm gramajlar' },
  { deger: '100', etiket: '100 g +' },
  { deger: '120', etiket: '120 g +' },
  { deger: '150', etiket: '150 g +' },
  { deger: '200', etiket: '200 g +' },
  { deger: '250', etiket: '250 g +' },
  { deger: '300', etiket: '300 g +' },
]

const SIRALAMALAR = [
  { deger: 'price', etiket: 'En ucuz' },
  { deger: '-price', etiket: 'En pahalı' },
  { deger: '-grams', etiket: 'En büyük porsiyon' },
  { deger: '-rating', etiket: 'En yüksek puan' },
]

// Türkçe harflere duyarlı küçük harfe çevirir (arama için)
function kucuk(metin) {
  return (metin ?? '').toLocaleLowerCase('tr-TR').trim()
}

// Fiyatı "150 ₺" ya da "152,50 ₺" biçiminde yazar
function fiyatYaz(fiyat) {
  const sayi = Number(fiyat)
  const kurus = Number.isInteger(sayi) ? 0 : 2
  return `${sayi.toLocaleString('tr-TR', { minimumFractionDigits: kurus, maximumFractionDigits: 2 })} ₺`
}

function ComparePage() {
  const navigate = useNavigate()
  const [adresParametreleri] = useSearchParams()
  const [kategoriler, setKategoriler] = useState([])
  const [seciliKategori, setSeciliKategori] = useState(null)
  const [arama, setArama] = useState('')
  const [aramaSonuclari, setAramaSonuclari] = useState(null)
  // Arama sayfasından bir yemekle gelindiyse o yemek seçili açılır
  // Kullanıcı bir yemeğe basınca sonuçlar yüklenir yüklenmez sayfa oraya kayar
  const sonucRef = useRef(null)
  const [asagiKaydir, setAsagiKaydir] = useState(false)

  const [seciliUrun, setSeciliUrun] = useState(
    adresParametreleri.get('urun')
      ? { id: Number(adresParametreleri.get('urun')), name: adresParametreleri.get('ad') ?? '' }
      : null
  )
  const [siralama, setSiralama] = useState('price')
  const [minGram, setMinGram] = useState('')
  const [gramsizleriGoster, setGramsizleriGoster] = useState(false)
  const [sonuc, setSonuc] = useState(null)
  // Seçilen yemeğin menü hâlleri (örneğin "Tavuk Döner" için "Tavuk Döner Menü")
  const [menuSonuclari, setMenuSonuclari] = useState([])
  const [yukleniyor, setYukleniyor] = useState(false)
  const [hata, setHata] = useState('')

  const token = localStorage.getItem('obumu_token')
  // Karşılaştırma herkese açık; giriş yapılmışsa token da gönderilir
  const headers = token ? { Authorization: `Token ${token}` } : {}

  // Oturumun süresi dolduysa: oturumu kapat, sayfayı misafir olarak yeniden aç
  function girisKontrol(response) {
    if (response.status === 401) {
      localStorage.removeItem('obumu_token')
      localStorage.removeItem('obumu_user')
      window.location.reload()
      return false
    }
    return true
  }

  // 1) Yemek türlerini getir (in_menu=1: sadece en az bir restoranın menüsünde olanlar)
  useEffect(() => {
    fetch(`${API_URL}/api/products/categories/?in_menu=1`, { headers })
      .then((response) => (girisKontrol(response) ? response.json() : []))
      .then((data) => {
        setKategoriler(data)
        if (data.length > 0) setSeciliKategori(data[0])
      })
      .catch(() => setHata('Yemek türleri yüklenemedi. Lütfen biraz sonra tekrar dene.'))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // 2) Arama kutusuna yazıldıkça ürün ara
  useEffect(() => {
    if (arama.trim() === '') {
      setAramaSonuclari(null)
      return
    }
    const bekle = setTimeout(() => {
      fetch(`${API_URL}/api/products/?search=${encodeURIComponent(arama)}&in_menu=1`, { headers })
        .then((response) => (girisKontrol(response) ? response.json() : []))
        .then((data) => setAramaSonuclari(data))
        .catch(() => setAramaSonuclari([]))
    }, 300)
    return () => clearTimeout(bekle)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [arama])

  // 3) Seçilen ürünün fiyatlarını getir
  useEffect(() => {
    if (!seciliUrun) return
    setYukleniyor(true)
    setHata('')
    const parametreler = new URLSearchParams({ ordering: siralama })
    // Kutucuk işaretliyse gramaj filtresini burada (tarayıcıda) biz yaparız,
    // böylece gramajı belirtilmeyen ürünler de gelir
    if (minGram && !gramsizleriGoster) parametreler.set('min_grams', minGram)

    fetch(`${API_URL}/api/products/${seciliUrun.id}/compare/?${parametreler}`, { headers })
      .then((response) => (girisKontrol(response) ? response.json() : null))
      .then((data) => {
        if (data && minGram && gramsizleriGoster) {
          const gramli = data.results.filter((satir) => satir.grams && satir.grams >= Number(minGram))
          const gramsiz = data.results.filter((satir) => !satir.grams)
          data = { ...data, results: [...gramli, ...gramsiz] }
        }
        setSonuc(data)
      })
      .catch(() => setHata('Fiyatlar yüklenemedi. Lütfen biraz sonra tekrar dene.'))
      .finally(() => setYukleniyor(false))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [seciliUrun, siralama, minGram, gramsizleriGoster])

  // 4) "Menü olarak da var": backend bu çeşidi içeren menüleri in_menus ile veriyor.
  //    (Eski backend'de in_menus yoksa, adında bu yemeğin adı geçen menü çeşitlerini ararız.)
  useEffect(() => {
    if (sonuc && Array.isArray(sonuc.in_menus)) {
      setMenuSonuclari(sonuc.in_menus)
      return
    }
    setMenuSonuclari([])
    if (!sonuc || !seciliUrun || !seciliUrun.name) return
    const aranan = kucuk(seciliUrun.name)
    const menuCesitleri = kategoriler
      .filter((k) => kucuk(k.name).includes('menü'))
      .flatMap((k) => k.products ?? [])
      .filter((p) => p.id !== seciliUrun.id && kucuk(p.name).includes(aranan))
    if (menuCesitleri.length === 0) return

    let iptal = false
    Promise.all(
      menuCesitleri.map((p) =>
        fetch(`${API_URL}/api/products/${p.id}/compare/?ordering=price`, { headers })
          .then((r) => (r.ok ? r.json() : { results: [] }))
          .then((data) => data.results.map((satir) => ({ ...satir, menuCesidi: p.name })))
          .catch(() => [])
      )
    ).then((listeler) => {
      if (!iptal) setMenuSonuclari(listeler.flat().sort((a, b) => Number(a.price) - Number(b.price)))
    })
    return () => {
      iptal = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sonuc, kategoriler])

  // Yemek seçilip fiyatlar gelince sonuçlara kaydır (kullanıcı kendisi aşağı inmek zorunda kalmasın)
  useEffect(() => {
    if (!asagiKaydir || yukleniyor || !sonuc || !sonucRef.current) return
    // Sabit üst menü yok; başlık biraz boşlukla görünsün
    const ust = sonucRef.current.getBoundingClientRect().top + window.scrollY - 12
    window.scrollTo({ top: ust, behavior: 'smooth' })
    setAsagiKaydir(false)
  }, [asagiKaydir, yukleniyor, sonuc])

  // Seçilen yemek bir içecek mi? (içeceklerde gramaj seçimi gösterilmez)
  const seciliIcecek = icecekMi(sonuc?.results?.[0]?.product?.category ?? seciliKategori?.name)

  // Sıralama ve gramaj varsayılandan farklıysa "Temizle" görünür
  const filtreVar = siralama !== 'price' || minGram !== '' || gramsizleriGoster
  function filtreleriTemizle() {
    setSiralama('price')
    setMinGram('')
    setGramsizleriGoster(false)
  }

  // Restoran adına tıklanınca: tıklamayı kaydet ve detay sayfasına git
  function restoranaGit(id) {
    fetch(`${API_URL}/api/restaurants/${id}/click/`, { method: 'POST', headers }).catch(() => {})
    navigate(`/restoran/${id}`)
  }

  const gosterilenUrunler = aramaSonuclari ?? seciliKategori?.products ?? []
  const enUcuzFiyat =
    sonuc && sonuc.results.length > 0 ? Math.min(...sonuc.results.map((s) => Number(s.price))) : null

  return (
    <div className="app">
      {/* ARKA PLAN SÜSLERİ (ana sayfadaki gibi) */}
      <PageDecorations />
      {/* ÜST MENÜ */}
      <Header />

      <main className="compare-page">
        <Link to="/" className="detail-back">
          ← Ana sayfaya dön
        </Link>

        {/* SEÇİM PANELİ */}
        <section className="compare-picker">
          <h1>Fiyat Karşılaştırması</h1>
          <p>Bir yemek seç, Erdemli'deki restoranların fiyatlarını yan yana gör.</p>

          <input
            className="compare-search"
            type="text"
            placeholder="Yemek ara... (örneğin: tavuk döner)"
            value={arama}
            onChange={(e) => setArama(e.target.value)}
          />

          {aramaSonuclari === null && (
            <div className="compare-chips">
              {kategoriler.map((kategori) => (
                <button
                  key={kategori.id}
                  className={seciliKategori?.id === kategori.id ? 'chip chip-active' : 'chip'}
                  onClick={() => setSeciliKategori(kategori)}
                >
                  {kategori.name}
                </button>
              ))}
            </div>
          )}

          <div className="compare-products">
            {gosterilenUrunler.length === 0 && aramaSonuclari !== null && (
              <p className="compare-empty">Aradığın yemek bulunamadı.</p>
            )}
            {gosterilenUrunler.map((urun) => (
              <button
                key={urun.id}
                className={seciliUrun?.id === urun.id ? 'product-chip product-chip-active' : 'product-chip'}
                onClick={() => {
                  setSeciliUrun(urun)
                  setAsagiKaydir(true)
                }}
              >
                {urun.name}
              </button>
            ))}
          </div>
        </section>

        {hata && <p className="restaurants-message">{hata}</p>}

        {/* SONUÇLAR */}
        {seciliUrun && (
          <section className="compare-results" ref={sonucRef}>
            <div className="compare-results-head">
              <h2>
                {seciliUrun.name}
                {sonuc && <span> · {sonuc.results.length} seçenek</span>}
              </h2>

              <div className="compare-tools">
                <select value={siralama} onChange={(e) => setSiralama(e.target.value)}>
                  {SIRALAMALAR.map((s) => (
                    <option key={s.deger} value={s.deger}>
                      {s.etiket}
                    </option>
                  ))}
                </select>
                {!seciliIcecek && (
                  <select value={minGram} onChange={(e) => setMinGram(e.target.value)}>
                    {GRAMAJLAR.map((g) => (
                      <option key={g.deger} value={g.deger}>
                        {g.etiket}
                      </option>
                    ))}
                  </select>
                )}
                {filtreVar && (
                  <button type="button" className="filter-clear" onClick={filtreleriTemizle}>
                    ✕ Temizle
                  </button>
                )}
              </div>
            </div>

            {minGram && !seciliIcecek && (
              <label className="compare-check">
                <input
                  type="checkbox"
                  checked={gramsizleriGoster}
                  onChange={(e) => setGramsizleriGoster(e.target.checked)}
                />
                Gramajı belirtilmeyenleri de göster
              </label>
            )}

            {yukleniyor && <p className="compare-empty">Fiyatlar yükleniyor...</p>}

            {!yukleniyor && sonuc && sonuc.results.length === 0 && (
              <p className="compare-empty">Bu seçimle eşleşen fiyat bulunamadı.</p>
            )}

            {/* SAĞA KAYAN RESTORAN KARTLARI VE HARİTA */}
            {!yukleniyor && sonuc && (
              <CompareShowcase
                sonuclar={sonuc.results}
                menuSonuclari={menuSonuclari}
                enUcuzFiyat={enUcuzFiyat}
                headers={headers}
                restoranaGit={restoranaGit}
              />
            )}

            {!yukleniyor && sonuc && sonuc.results.length > 0 && <h3 className="compare-list-title">Tüm seçenekler (liste)</h3>}

            {!yukleniyor && sonuc && (
              <ul className="compare-list">
                {sonuc.results.map((satir, sira) => (
                  <li key={satir.id} className="compare-row">
                    <span className="compare-rank">{sira + 1}</span>

                    <div className="compare-main">
                      <button className="compare-restaurant" onClick={() => restoranaGit(satir.restaurant.id)}>
                        {satir.restaurant.name}
                      </button>
                      <small>
                        {satir.name}
                        {satir.restaurant.total_reviews > 0
                          ? ` · ⭐ ${satir.restaurant.average_rating}`
                          : ''}
                        {satir.restaurant.has_delivery ? ' · Paket servisi var' : ''}
                      </small>
                    </div>

                    {satir.grams ? (
                      <span className="compare-grams">{satir.grams_display}</span>
                    ) : icecekMi(satir.product?.category) ? null : (
                      <span className="compare-grams compare-grams-unknown">Gramaj belirtilmemiş</span>
                    )}

                    <div className="compare-price">
                      {Number(satir.price) === enUcuzFiyat && <span className="compare-best">En uygun</span>}
                      <strong>{fiyatYaz(satir.price)}</strong>
                    </div>
                  </li>
                ))}
              </ul>
            )}

            {/* MENÜ OLARAK DA SATANLAR */}
            {!yukleniyor && menuSonuclari.length > 0 && (
              <div className="compare-menus">
                <h3 className="compare-list-title">🍱 Menü olarak da var</h3>
                <p className="compare-menus-hint">
                  Bu restoranlar {seciliUrun.name} ürününü menü olarak da satıyor. Menünün içeriği için restorana göz atabilirsin.
                </p>
                <ul className="compare-list">
                  {menuSonuclari.map((satir) => (
                    <li key={`m${satir.id}`} className="compare-row">
                      <span className="compare-menu-badge">Menü</span>
                      <div className="compare-main">
                        <button className="compare-restaurant" onClick={() => restoranaGit(satir.restaurant.id)}>
                          {satir.restaurant.name}
                        </button>
                        <small>
                          {satir.name}
                          {satir.description ? ` · ${satir.description}` : ''}
                          {satir.restaurant.has_delivery ? ' · Paket servisi var' : ''}
                        </small>
                      </div>
                      <div className="compare-price">
                        <strong>{fiyatYaz(satir.price)}</strong>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>
        )}
      </main>

      {/* ALT BİLGİ */}
      <Footer />
    </div>
  )
}

export default ComparePage