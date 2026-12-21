import type { AppStatus, DocType, Verdict } from "./api";

export const STATUS: Record<AppStatus, { label: string; tone: string }> = {
  TASLAK: { label: "Taslak", tone: "bg-slate-100 text-slate-700 ring-slate-300" },
  YUKLENDI: { label: "Belge yüklendi", tone: "bg-sky-50 text-sky-800 ring-sky-300" },
  ON_DENETIM_UYGUN: { label: "Ön denetim uygun", tone: "bg-emerald-50 text-emerald-800 ring-emerald-300" },
  ON_DENETIM_HATALI: { label: "Ön denetimde hata", tone: "bg-rose-50 text-rose-800 ring-rose-300" },
  DUZELTME_ISTENDI: { label: "Düzeltme istendi", tone: "bg-amber-50 text-amber-900 ring-amber-300" },
  ONAYLANDI: { label: "Komisyon onayladı", tone: "bg-emerald-100 text-emerald-900 ring-emerald-400" },
  BUROYA_GONDERILDI: { label: "Staj bürosunda", tone: "bg-violet-50 text-violet-800 ring-violet-300" },
  OKUL_ONAYI_VERILDI: { label: "Okul onayı verildi", tone: "bg-emerald-700 text-white ring-emerald-700" },
  DEFTER_YUKLENDI: { label: "Defter yüklendi", tone: "bg-sky-50 text-sky-800 ring-sky-300" },
  DEFTER_DUZELTME_ISTENDI: { label: "Defter düzeltmesi", tone: "bg-amber-50 text-amber-900 ring-amber-300" },
  DEFTER_KABUL_EDILDI: { label: "Defter kabul edildi", tone: "bg-emerald-50 text-emerald-800 ring-emerald-300" },
  TAMAMLANDI: { label: "Tamamlandı", tone: "bg-slate-900 text-white ring-slate-900" },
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
  EK2: { label: "EK-2 Ücret belgesi", hint: "Ücretli staj için PDF", accept: ".pdf,application/pdf" },
  EXCEL: {
    label: "Ücret Excel tablosu", hint: "Ücretli staj için .xlsx",
    accept: ".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  },
  ONAY_BELGESI: { label: "Okul onay belgesi", hint: "Staj bürosunun imzaladığı PDF", accept: ".pdf,application/pdf" },
  DEFTER: { label: "Staj defteri", hint: "Taranmış defter, tek PDF", accept: ".pdf,application/pdf" },
  SICIL_FISI: { label: "Sicil fişi", hint: "Mühürlü zarftan çıkan fişin taraması (PDF)", accept: ".pdf,application/pdf" },
};

export const VERDICT: Record<Verdict, { label: string; tone: string }> = {
  "doğru": { label: "Uygun", tone: "text-emerald-700" },
  "yanlış": { label: "Hatalı", tone: "text-rose-700" },
  "belirsiz": { label: "Komisyon bakacak", tone: "text-amber-700" },
};

export const OBJECTABLE = new Set([19, 20, 22]);

export function trDate(iso: string): string {
  // Backend UTC döndürür; saat dilimi eki yoksa UTC kabul et.
  const d = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(iso) ? iso : `${iso}Z`);
  return d.toLocaleString("tr-TR", { dateStyle: "medium", timeStyle: "short" });
}

export function donemSecenekleri(today = new Date()): string[] {
  const y = today.getMonth() >= 8 ? today.getFullYear() : today.getFullYear() - 1; // Eylül'de yeni yıl
  const ad = (x: number) => `${x}-${String(x + 1).slice(2)}`;
  return [ad(y), ad(y + 1), ad(y - 1)]; // ilk seçenek varsayılan; geçen yıl geç başvuru/demo için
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
  { ad: "Okul onayı · staj", durumlar: ["OKUL_ONAYI_VERILDI"] },
  { ad: "Defter incelemesi", durumlar: ["DEFTER_YUKLENDI", "DEFTER_DUZELTME_ISTENDI", "DEFTER_KABUL_EDILDI"] },
  { ad: "Tamamlandı · danışman notu", durumlar: ["TAMAMLANDI"] },
];

/** Staj yolculuğunun altı aşamasının rengi; dot kartların üst şeridinde de kullanılır (soldan sağa .serit ile aynı sıra).
 *  Sınıflar Tailwind'in görebilmesi için tam yazılır. */
export const ASAMA = [
  { dot: "bg-sky-500", rozet: "bg-sky-600 ring-sky-100", metin: "text-sky-700" },
  { dot: "bg-brand-500", rozet: "bg-brand-600 ring-brand-100", metin: "text-brand-700" },
  { dot: "bg-violet-500", rozet: "bg-violet-600 ring-violet-100", metin: "text-violet-700" },
  { dot: "bg-teal-500", rozet: "bg-teal-600 ring-teal-100", metin: "text-teal-700" },
  { dot: "bg-amber-400", rozet: "bg-amber-600 ring-amber-100", metin: "text-amber-700" },
  { dot: "bg-emerald-500", rozet: "bg-emerald-600 ring-emerald-100", metin: "text-emerald-700" },
] as const;
