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

// Ana sayfadaki arka plan süslerinin aynısı, diğer sayfalar için:
// içeriğin iki yanındaki boşluklara yerleşir, içeriğin altında kalır.
function PageDecorations() {
  return (
    <div className="page-decorations" aria-hidden="true">
      {/* SOL TARAF */}
      <img src={solUstCizgi} alt="" className="pd-sol-ust-cizgi" />
      <img src={hamburger} alt="" className="pd-hamburger" />
      <img src={solKenarCizgiNoktalar} alt="" className="pd-sol-kenar" />
      <img src={makarna} alt="" className="pd-makarna" />
      <img src={patates} alt="" className="pd-patates" />
      <img src={solAltCizgi} alt="" className="pd-sol-alt-cizgi" />

      {/* SAĞ TARAF */}
      <img src={sagTarafCizgi} alt="" className="pd-sag-taraf-cizgi" />
      <img src={pizza} alt="" className="pd-pizza" />
      <img src={kola} alt="" className="pd-kola" />
      <img src={sagAltYaprak} alt="" className="pd-sag-alt-yaprak" />
      <img src={tavukDoner} alt="" className="pd-tavuk-doner" />
      <img src={solAltKose} alt="" className="pd-sag-alt-kose" />
    </div>
  )
}

export default PageDecorations
