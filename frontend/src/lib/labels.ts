import type { AppStatus, DocType, Verdict } from "./api";

export const STATUS: Record<AppStatus, { label: string; tone: string }> = {
  TASLAK: { label: "Taslak", tone: "bg-muted text-foreground ring-input" },
  YUKLENDI: { label: "Komisyon incelemesinde", tone: "bg-sky-50 dark:bg-sky-950 text-sky-800 dark:text-sky-200 ring-sky-300 dark:ring-sky-700" },
  // Eski kayıtlar: denetim artık durum değiştirmez.
  ON_DENETIM_UYGUN: { label: "Komisyon incelemesinde", tone: "bg-sky-50 dark:bg-sky-950 text-sky-800 dark:text-sky-200 ring-sky-300 dark:ring-sky-700" },
  ON_DENETIM_HATALI: { label: "Komisyon incelemesinde", tone: "bg-sky-50 dark:bg-sky-950 text-sky-800 dark:text-sky-200 ring-sky-300 dark:ring-sky-700" },
  DUZELTME_ISTENDI: { label: "Düzeltme istendi", tone: "bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200 ring-amber-300 dark:ring-amber-700" },
  ONAYLANDI: { label: "Komisyon onayladı", tone: "bg-emerald-50 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-200 ring-emerald-300 dark:ring-emerald-700" },
  BUROYA_GONDERILDI: { label: "Staj bürosunda", tone: "bg-violet-50 dark:bg-violet-950 text-violet-800 dark:text-violet-200 ring-violet-300 dark:ring-violet-700" },
  OKUL_ONAYI_VERILDI: { label: "Okul onayı verildi", tone: "bg-emerald-700 text-white ring-emerald-700" },
  DEFTER_YUKLENDI: { label: "Defter yüklendi", tone: "bg-sky-50 dark:bg-sky-950 text-sky-800 dark:text-sky-200 ring-sky-300 dark:ring-sky-700" },
  DEFTER_DUZELTME_ISTENDI: { label: "Defter düzeltmesi", tone: "bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200 ring-amber-300 dark:ring-amber-700" },
  DEFTER_KABUL_EDILDI: { label: "Defter kabul edildi", tone: "bg-emerald-50 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-200 ring-emerald-300 dark:ring-emerald-700" },
  TAMAMLANDI: { label: "Tamamlandı", tone: "bg-primary text-primary-foreground ring-primary" },
};

/** Defter yüklenebilen aşama (backend DEFTER_STAGE ile aynı). */
export const DEFTER_STAGE = new Set<AppStatus>(["OKUL_ONAYI_VERILDI", "DEFTER_YUKLENDI", "DEFTER_DUZELTME_ISTENDI"]);

/** Öğrencinin belge yükleyebildiği durumlar (backend STUDENT_EDITABLE ile aynı). */
export const STUDENT_EDITABLE = new Set<AppStatus>([
  "TASLAK", "YUKLENDI", "ON_DENETIM_UYGUN", "ON_DENETIM_HATALI", "DUZELTME_ISTENDI",
]);
/** Komisyon kararı bekleyen durumlar. */
export const REVIEWABLE = new Set<AppStatus>(["YUKLENDI", "ON_DENETIM_UYGUN", "ON_DENETIM_HATALI", "DUZELTME_ISTENDI"]);

export const DOC: Record<DocType, { label: string; hint: string; accept: string }> = {
  EK1: { label: "EK-1 Zorunlu Staj Kabul Formu", hint: "Firmaya imzalatılmış, ıslak imzalı PDF", accept: ".pdf,application/pdf" },
  EK2: { label: "EK-2 Ücret belgesi", hint: "Sitede doldurup imzalatılmış PDF", accept: ".pdf,application/pdf" },
  EXCEL: {
    label: "Ücret Excel tablosu", hint: "Formları doldurunca kendiliğinden eklenir",
    accept: ".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  },
  ONAY_BELGESI: { label: "Okul onay belgesi", hint: "Staj bürosunun imzaladığı PDF", accept: ".pdf,application/pdf" },
  DEFTER: { label: "Staj defteri", hint: "Taranmış defter, tek PDF", accept: ".pdf,application/pdf" },
  SICIL_FISI: { label: "Sicil fişi", hint: "Staj bitince firmanın doldurduğu fişi tarayıp PDF olarak yükleyin.", accept: ".pdf,application/pdf" },
};

export const VERDICT: Record<Verdict, { label: string; tone: string }> = {
  "doğru": { label: "Uygun", tone: "text-emerald-800 dark:text-emerald-200" },
  "yanlış": { label: "Hatalı", tone: "text-rose-800 dark:text-rose-200" },
  "belirsiz": { label: "Elle bakılacak", tone: "text-amber-800 dark:text-amber-200" },
};

export function trDate(iso: string): string {
  // Backend UTC döndürür; saat dilimi eki yoksa UTC kabul et.
  const d = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(iso) ? iso : `${iso}Z`);
  return d.toLocaleString("tr-TR", { dateStyle: "medium", timeStyle: "short" });
}

export function donemSecenekleri(today = new Date()): string[] {
  const y = today.getMonth() >= 8 ? today.getFullYear() : today.getFullYear() - 1; // Eylül'de yeni yıl
  const ad = (x: number) => `${x}-${String(x + 1).slice(2)}`;
  return [ad(y), ad(y + 1)]; // ilk seçenek varsayılan; geçmiş yıla başvurulmaz
}

export function trDay(iso: string): string {
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric" });
}

/** Öğrencinin görebileceği süreç adımları (ana sayfa zaman çizelgesi). */
export const SUREC: { ad: string; durumlar: AppStatus[] }[] = [
  { ad: "Başvuru", durumlar: ["TASLAK"] },
  { ad: "Evrak incelemesi", durumlar: ["YUKLENDI", "ON_DENETIM_UYGUN", "ON_DENETIM_HATALI", "DUZELTME_ISTENDI"] },
  { ad: "Komisyon onayı", durumlar: ["ONAYLANDI"] },
  { ad: "Staj bürosu / sigorta", durumlar: ["BUROYA_GONDERILDI"] },
  { ad: "Okul onayı ve staj", durumlar: ["OKUL_ONAYI_VERILDI"] },
  { ad: "Defter incelemesi", durumlar: ["DEFTER_YUKLENDI", "DEFTER_DUZELTME_ISTENDI", "DEFTER_KABUL_EDILDI"] },
  { ad: "Tamamlandı", durumlar: ["TAMAMLANDI"] },
];
