import { useEffect, useRef, useState } from 'react'
import hamburger from './assets/hamburger.png'
import pizza from './assets/pizza.png'
import tavukDoner from './assets/tavuk-doner.png'
import patates from './assets/patates.png'
import kola from './assets/kola.png'
import makarna from './assets/makarna.png'
import solUstCizgi from './assets/sol-ust-cizgi.svg'
import solKenarCizgiNoktalar from './assets/sol-kenar-cizgi-noktalar.svg'
import solAltCizgi from './assets/sol-alt-cizgi-yaprak.png'
import sagTarafCizgi from './assets/sag-taraf-cizgi-yaprak.svg'
import sagAltYaprak from './assets/sag-alt-yaprak.png'
import solAltKose from './assets/sol-alt-kose.png'
import './PageDecorations.css'

// Bir "desen" bloğunun yüksekliği (px). Sayfa uzadıkça bu blok aşağıya doğru tekrarlanır.
const DESEN_YUKSEKLIGI = 1300

// Ana sayfadaki arka plan süslerinin aynısı, diğer sayfalar için:
// içeriğin iki yanındaki boşluklara yerleşir, içeriğin altında kalır.
// Sayfa uzadıkça (uzun menü, çok restoran) süsler aşağıya doğru kendini tekrarlar;
// her ikinci blok ayna görüntüsü olur ki desen tekdüze durmasın.
function PageDecorations() {
  const kutuRef = useRef(null)
  const [blokSayisi, setBlokSayisi] = useState(1)

  // Sayfanın yüksekliğini izle; uzadıkça/kısaldıkça blok sayısını güncelle
  useEffect(() => {
    const kutu = kutuRef.current
    if (!kutu || typeof ResizeObserver === 'undefined') return
    const gozlemci = new ResizeObserver(([kayit]) => {
      const yukseklik = kayit.contentRect.height
      setBlokSayisi(Math.max(1, Math.ceil(yukseklik / DESEN_YUKSEKLIGI)))
    })
    gozlemci.observe(kutu)
    return () => gozlemci.disconnect()
  }, [])

  return (
    <div className="page-decorations" aria-hidden="true" ref={kutuRef}>
      {Array.from({ length: blokSayisi }, (_, sira) => (
        <div
          key={sira}
          className={sira % 2 === 1 ? 'pd-tile pd-tile-mirror' : 'pd-tile'}
          style={{ top: sira * DESEN_YUKSEKLIGI }}
        >
          {/* SOL TARAF */}
          <img src={solUstCizgi} alt="" className="pd-sol-ust-cizgi" />
          <img src={hamburger} alt="" className="pd-hamburger" />
          <img src={solKenarCizgiNoktalar} alt="" className="pd-sol-kenar" />
          <img src={makarna} alt="" className="pd-makarna" />
          <img src={patates} alt="" className="pd-patates" />

          {/* SAĞ TARAF */}
          <img src={sagTarafCizgi} alt="" className="pd-sag-taraf-cizgi" />
          <img src={pizza} alt="" className="pd-pizza" />
          <img src={kola} alt="" className="pd-kola" />
          <img src={sagAltYaprak} alt="" className="pd-sag-alt-yaprak" />
          <img src={tavukDoner} alt="" className="pd-tavuk-doner" />
        </div>
      ))}

      {/* SAYFANIN EN ALTI (alt bilginin hemen üstü) */}
      <img src={solAltCizgi} alt="" className="pd-sol-alt-cizgi" />
      <img src={solAltKose} alt="" className="pd-sag-alt-kose" />
    </div>
  )
}

export default PageDecorations
