import type { AppStatus, DocType, Verdict } from "./api";

export const STATUS: Record<AppStatus, { label: string; tone: string }> = {
  TASLAK: { label: "Taslak", tone: "bg-stone-100 text-stone-700 ring-stone-300" },
  YUKLENDI: { label: "Belge yüklendi", tone: "bg-sky-50 text-sky-800 ring-sky-300" },
  ON_DENETIM_UYGUN: { label: "Ön denetim uygun", tone: "bg-emerald-50 text-emerald-800 ring-emerald-300" },
  ON_DENETIM_HATALI: { label: "Düzeltme gerekli", tone: "bg-rose-50 text-rose-800 ring-rose-300" },
};

export const DOC: Record<DocType, { label: string; hint: string; accept: string }> = {
  EK1: { label: "EK-1 Zorunlu Staj Kabul Formu", hint: "Firmaya imzalatılmış, ıslak imzalı PDF", accept: ".pdf,application/pdf" },
  EK2: { label: "EK-2 Ücret belgesi", hint: "Ücretli staj için PDF", accept: ".pdf,application/pdf" },
  EXCEL: {
    label: "Ücret Excel tablosu", hint: "Ücretli staj için .xlsx",
    accept: ".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  },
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
  return [`${y}-${String(y + 1).slice(2)}`, `${y + 1}-${String(y + 2).slice(2)}`];
}
