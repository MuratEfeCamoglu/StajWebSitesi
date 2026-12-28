/** Stajın zaman çizgisi: geniş ekranda soldan sağa, dar ekranda yukarıdan aşağıya tek kesintisiz çizgi. */
const DURAKLAR = [
  { an: "30 gün önce", is: "Başvuru açılır", parca: "basvuru" },
  { an: "15 gün önce", is: "Başvuru için son gün", parca: "bekleme" },
  { an: "3 gün önce", is: "e-Devlet'te 4A belgesini kontrol et", parca: "bekleme" },
  { an: "20 iş günü", is: "Staj, defter ve vlog", parca: "staj" },
  { an: "1 ay içinde", is: "Güz dönemi başlayınca defteri ve sicil fişini teslim et", parca: "teslim" },
] as const;

export function StajCizgisi() {
  return (
    <ol aria-label="Staj takvimi" className="cizgi">
      {DURAKLAR.map((d) => (
        <li key={d.an} data-parca={d.parca}>
          <span className="cizgi-parca" aria-hidden>
            {d.parca === "staj" && Array.from({ length: 20 }, (_, i) => <i key={i} />)}
          </span>
          <span className="block">
            <strong className="block text-lg leading-tight font-bold sm:text-xl">{d.an}</strong>
            <span className="mt-1 block max-w-[26ch] text-sm text-muted-foreground">{d.is}</span>
          </span>
        </li>
      ))}
    </ol>
  );
}
