// İçecek mi? (Kahve, İçecek, Soğuk İçecekler, Kahveler...)
// Backend'in menü sıralamasındaki kuralla aynı: tür adında "kahve" ya da "içecek" geçiyorsa.
// İçeceklerde gramaj olmadığı için "Gramaj belirtilmemiş" yazısı gösterilmez.
export function icecekMi(turAdi) {
  const sade = (turAdi ?? '')
    .toLocaleLowerCase('tr-TR')
    .replace(/ç/g, 'c')
    .replace(/ğ/g, 'g')
    .replace(/ı/g, 'i')
    .replace(/ö/g, 'o')
    .replace(/ş/g, 's')
    .replace(/ü/g, 'u')
  return sade.includes('kahve') || sade.includes('icecek')
}
