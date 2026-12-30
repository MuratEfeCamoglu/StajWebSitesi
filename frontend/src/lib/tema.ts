/** Tema: varsayılan koyu (html.dark); açık seçilirse tarayıcıda saklanır. */
const ANAHTAR = "tema";

/** layout.tsx <head> içinde, sayfa çizilmeden çalışır. */
export const TEMA_BETIGI = `try{if(localStorage.getItem("${ANAHTAR}")==="acik")document.documentElement.classList.remove("dark")}catch{}`;

function uygula(koyu: boolean) {
  document.documentElement.classList.toggle("dark", koyu);
  // Mobil adres çubuğu sayfa zeminiyle aynı renkte olsun.
  document.querySelector('meta[name="theme-color"]')
    ?.setAttribute("content", getComputedStyle(document.documentElement).getPropertyValue("--background").trim());
}

export const kayitliTemayiUygula = () => uygula(localStorage.getItem(ANAHTAR) !== "acik");

export function temaDegistir() {
  const koyu = !document.documentElement.classList.contains("dark");
  uygula(koyu);
  localStorage.setItem(ANAHTAR, koyu ? "koyu" : "acik");
}
