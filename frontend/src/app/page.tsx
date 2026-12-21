"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ChatWidget } from "@/components/ChatWidget";
import { Logo } from "@/components/Shell";
import { api, homeFor, token, type Bilgi, type User } from "@/lib/api";
import { ASAMA } from "@/lib/labels";

/** Herkese açık staj sayfası: öğrenci, danışman, komisyon giriş yapmadan her bilgiye ulaşır.
 *  Giriş yalnız başvuru yapmak / panel için gerekir. */

const ADIMLAR = [
  ["Staj yeri bul", "Yazılım/donanım alanında çalışan ve sorumlu mühendisi olan bir işyeri. Uygunluğa komisyon karar verir."],
  ["Formları doldur", "EK-1 (yaz) ya da EK-1A (dönem içi); ücretliyse EK-2 ve EK-3. İşyeri ıslak imza + kaşe basar."],
  ["Sistemden başvur", "Başlangıçtan en geç 15, en erken 30 gün önce. Formlar yapay zekâ ile ön denetimden geçer."],
  ["Onay ve SGK", "Komisyon onaylar, fakülte SGK girişini yapar. Başlamadan 3 gün önce e-Devlet'te 4A belgesini kontrol et."],
  ["Staj, defter, vlog", "Her gün için en az 1 defter sayfası (işyeri imzalı), en az 10 dakikalık vlog."],
  ["Teslim", "Defter tek PDF olarak yüklenir; sicil fişi kapalı zarfla elden. Yaz stajı için son gün 30 Ekim 2026."],
];

const TARIHLER = [
  ["1 Haziran – 15 Temmuz", "Yaz stajı başvuruları"],
  ["Her ayın 10'u", "Dönem içi staj başvurusu son günü"],
  ["Başlangıçtan 15–30 gün önce", "Başvuru penceresi"],
  ["30 Ekim 2026, mesai bitimi", "2026 yaz stajı defter + sicil fişi teslimi"],
];

type Bolum = { baslik: string; maddeler: string[]; paragraf: string[] };

/** yonerge.md → bölümler ("## başlık", "N. madde", düz paragraf). */
function bolumler(md: string): Bolum[] {
  const out: Bolum[] = [];
  for (const raw of md.split("\n")) {
    const line = raw.trim().replaceAll("`", "");
    if (!line || line.startsWith("# ")) continue;
    if (line.startsWith("## ")) out.push({ baslik: line.slice(3), maddeler: [], paragraf: [] });
    else if (out.length && /^\d+\.\s/.test(line)) out[out.length - 1].maddeler.push(line.replace(/^\d+\.\s/, ""));
    else if (out.length) out[out.length - 1].paragraf.push(line);
  }
  return out;
}

const kart = "rounded-2xl border border-slate-200 bg-white p-5 shadow-sm";

/** Dosya türü rozetinin rengi: PDF kırmızı, Word mavi, Excel yeşil (alıştığımız uygulama renkleri). */
const TUR: Record<string, string> = {
  pdf: "bg-rose-50 text-rose-700 ring-rose-200",
  docx: "bg-sky-50 text-sky-700 ring-sky-200",
  xlsx: "bg-emerald-50 text-emerald-700 ring-emerald-200",
};

function Baslik({ children }: { children: React.ReactNode }) {
  return <h2 className="text-2xl font-bold tracking-tight text-slate-900">{children}</h2>;
}

export default function StajSayfasi() {
  const [bilgi, setBilgi] = useState<Bilgi | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    api.bilgi().then(setBilgi).catch((e) => setHata(e.message));
    if (token.get()) api.me().then(setUser).catch(() => token.clear());
  }, []);

  const basvuru = user?.role === "ogrenci" ? "/basvurular" : "/giris?next=/basvurular";

  return (
    <>
      <header className="sticky top-0 z-30 border-b border-white/10 bg-brand-950/95 text-white backdrop-blur">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-5 py-3">
          <span className="flex items-center gap-2.5 font-bold tracking-tight">
            <Logo className="size-8 bg-white/10 ring-1 ring-white/20" />
            BAÜN Bilgisayar Müh. · Staj
          </span>
          <nav className="flex items-center gap-5 text-sm">
            {[["#surec", "Süreç"], ["#belgeler", "Belgeler"], ["#kurallar", "Kurallar"], ["#sss", "SSS"]].map(([h, l]) => (
              <a key={h} href={h} className="hidden text-brand-200 hover:text-white sm:inline">{l}</a>
            ))}
            <Link href={user ? homeFor(user.role) : "/giris"}
                  className="rounded-lg bg-white px-3 py-1.5 font-semibold text-brand-800 shadow-sm hover:bg-brand-50">
              {user ? `Panelim (${user.ad_soyad})` : "Giriş yap"}
            </Link>
          </nav>
        </div>
      </header>

      <section className="aurora relative isolate overflow-hidden bg-brand-950 text-white">
        <div aria-hidden className="absolute inset-0 -z-10 opacity-[0.06]
          [background-image:linear-gradient(white_1px,transparent_1px),linear-gradient(90deg,white_1px,transparent_1px)] [background-size:32px_32px]" />
        <div className="relative mx-auto grid max-w-5xl gap-10 px-5 pt-14 md:grid-cols-[1.4fr_1fr] md:items-center md:pt-20">
          <div className="space-y-5">
            <h1 className="yuksel text-4xl font-extrabold leading-[1.1] tracking-tight md:text-5xl">
              Zorunlu staj: bilmeniz gereken her şey
            </h1>
            <p className="yuksel max-w-xl text-brand-100" style={{ "--d": "120ms" } as React.CSSProperties}>
              Toplam <strong className="text-white">40 iş günü</strong>: her biri 20 iş günü olan 2 staj. Kurallar, formlar,
              tarihler ve sık sorulan sorular bu sayfada; giriş gerekmez. Sağ alttaki asistana da sorabilirsiniz.
            </p>
            <div className="yuksel flex flex-wrap gap-3" style={{ "--d": "240ms" } as React.CSSProperties}>
              <Link href={basvuru}
                    className="rounded-lg bg-accent-400 px-5 py-3 text-sm font-bold text-brand-950 shadow-lg shadow-amber-500/25 transition hover:-translate-y-0.5 hover:bg-amber-300 active:translate-y-0 active:scale-[.98]">
                Staj başvurusu yap
              </Link>
              <a href="#belgeler" className="rounded-lg px-5 py-3 text-sm font-semibold text-white ring-1 ring-white/30 transition hover:bg-white/10 active:scale-[.98]">
                Formları indir
              </a>
            </div>
            <p className="yuksel text-xs text-brand-200" style={{ "--d": "320ms" } as React.CSSProperties}>
              Başvuru, takip ve defter yükleme için okul e-postanızla giriş yapmanız istenir.
            </p>
          </div>
          <div className="yuksel rounded-2xl bg-white/95 p-5 text-slate-900 shadow-2xl shadow-black/40 ring-1 ring-white/40 backdrop-blur"
               style={{ "--d": "200ms" } as React.CSSProperties}>
            <h2 className="flex items-center gap-2 font-bold text-brand-800">
              <svg aria-hidden viewBox="0 0 24 24" className="size-5 text-violet-600" fill="none" stroke="currentColor" strokeWidth="2">
                <rect x="3" y="5" width="18" height="16" rx="2" /><path d="M3 10h18M8 3v4M16 3v4" />
              </svg>
              Önemli tarihler
            </h2>
            <ul className="mt-3 divide-y divide-slate-100">
              {TARIHLER.map(([t, a], i) => (
                <li key={a} className="flex gap-3 py-2.5">
                  <span aria-hidden className={`mt-1.5 size-2.5 shrink-0 rounded-full ${[ASAMA[0], ASAMA[2], ASAMA[3], ASAMA[5]][i].dot}`} />
                  <span>
                    <span className="block text-sm font-semibold">{t}</span>
                    <span className="block text-sm text-slate-500">{a}</span>
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Staj yolculuğu şeridi: altı aşama, sayfa açılırken soldan sağa çizilir. */}
        <div className="relative mx-auto max-w-5xl px-5 pb-10 pt-12 md:pb-14">
          <ol className="relative grid grid-cols-6" aria-label="Staj aşamaları">
            <span aria-hidden className="serit ciz absolute left-[8.33%] right-[8.33%] top-[7px] h-1 rounded-full" />
            {ADIMLAR.map(([b], i) => (
              <li key={b} className="relative flex flex-col items-center gap-2 text-center">
                <span aria-hidden className={`yan size-[18px] rounded-full ring-4 ring-brand-950 ${ASAMA[i].dot}`}
                      style={{ "--d": `${600 + i * 200}ms` } as React.CSSProperties} />
                <a href="#surec" className="yuksel text-[11px] font-semibold leading-tight text-brand-100 hover:text-white sm:text-xs"
                   style={{ "--d": `${700 + i * 200}ms` } as React.CSSProperties}>
                  {b}
                </a>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <main className="mx-auto w-full max-w-5xl flex-1 space-y-16 px-5 py-14">
        <section id="surec" className="scroll-mt-20 space-y-6">
          <Baslik>Adım adım staj</Baslik>
          <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {ADIMLAR.map(([b, a], i) => (
              <li key={b} className="gorununce relative overflow-hidden rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition-shadow hover:shadow-md">
                <span aria-hidden className={`absolute inset-x-0 top-0 h-1 ${ASAMA[i].dot}`} />
                <span className={`grid size-9 place-items-center rounded-full text-sm font-bold text-white ring-4 ${ASAMA[i].rozet}`}>
                  {i + 1}
                </span>
                <p className={`mt-3 font-bold ${ASAMA[i].metin}`}>{b}</p>
                <p className="mt-1 text-sm leading-relaxed text-slate-600">{a}</p>
              </li>
            ))}
          </ol>
        </section>

        {hata && <p className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-800">Bilgiler yüklenemedi: {hata}</p>}
        {!bilgi && !hata && <p className="text-sm text-slate-500">Yükleniyor…</p>}

        {bilgi && (
          <>
            <section id="belgeler" className="scroll-mt-20 space-y-4">
              <Baslik>Belgeler ve formlar</Baslik>
              <ul className="grid gap-3 sm:grid-cols-2">
                {bilgi.belgeler.map((b) => (
                  <li key={b.dosya}>
                    <a href={api.belgeUrl(b.dosya)}
                       className="group flex items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm shadow-sm transition hover:border-brand-300 hover:bg-brand-50">
                      <span className="flex items-center gap-3">
                        <svg aria-hidden viewBox="0 0 24 24" className="size-5 shrink-0 text-brand-600" fill="none" stroke="currentColor" strokeWidth="1.8"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5Z" /><path d="M14 3v5h5M12 12v6m-3-3 3 3 3-3" /></svg>
                        <span className="font-medium text-slate-800 group-hover:text-brand-800">{b.ad}</span>
                      </span>
                      <span className={`shrink-0 rounded-md px-2 py-0.5 text-xs font-semibold uppercase ring-1 ring-inset ${TUR[b.dosya.split(".").pop() ?? ""] ?? "bg-slate-50 text-slate-600 ring-slate-200"}`}>
                        {b.dosya.split(".").pop()}
                      </span>
                    </a>
                  </li>
                ))}
              </ul>
              <p className="text-xs text-slate-500">
                Kaynak: ceng.balikesir.edu.tr/staj. Resmî sayfadaki güncel sürüm esastır.
              </p>
            </section>

            <section id="kurallar" className="scroll-mt-20 space-y-4">
              <Baslik>Kurallar</Baslik>
              <div className="space-y-3">
                {bolumler(bilgi.yonerge).map((b, i) => (
                  <details key={b.baslik} open={i === 0} className={`${kart} group`}>
                    <summary className="cursor-pointer font-semibold text-slate-900 marker:text-brand-600">{b.baslik}</summary>
                    {b.paragraf.map((p) => <p key={p} className="mt-2 text-sm text-slate-600">{p}</p>)}
                    <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm text-slate-700">
                      {b.maddeler.map((m) => <li key={m}>{m}</li>)}
                    </ul>
                  </details>
                ))}
              </div>
            </section>

            <section id="sss" className="scroll-mt-20 space-y-4">
              <Baslik>Sık sorulan sorular</Baslik>
              <div className="divide-y divide-slate-100 rounded-2xl border border-slate-200 bg-white shadow-sm">
                {bilgi.sss.map((q) => (
                  <details key={q.soru} className="px-5 py-3">
                    <summary className="cursor-pointer text-sm font-semibold marker:text-brand-600">{q.soru}</summary>
                    <p className="mt-2 text-sm text-slate-600">{q.yanit}</p>
                  </details>
                ))}
              </div>
            </section>

            <section className="grid gap-4 md:grid-cols-2">
              <div className={`${kart} relative overflow-hidden`}>
                <span aria-hidden className="absolute inset-x-0 top-0 h-1 bg-amber-400" />
                <h2 className="font-bold text-amber-800">Takvim ve tatiller</h2>
                <p className="mt-2 whitespace-pre-line text-sm text-slate-600">{bilgi.takvim}</p>
              </div>
              <div className={`${kart} relative overflow-hidden`}>
                <span aria-hidden className="absolute inset-x-0 top-0 h-1 bg-teal-500" />
                <h2 className="font-bold text-teal-800">İletişim</h2>
                <ul className="mt-2 space-y-1.5 text-sm text-slate-600">
                  <li>Staj komisyonu: Hüseyin Güneş, Hüseyin Ezirmik</li>
                  <li>SGK / sigorta: <a className="font-medium text-brand-700 underline" href="mailto:mfstaj@balikesir.edu.tr">mfstaj@balikesir.edu.tr</a></li>
                  <li>Asistanın yanıtlayamadığı sorular, giriş yaptıysanız komisyona iletilir.</li>
                </ul>
              </div>
            </section>
          </>
        )}
      </main>
      <footer className="bg-brand-950 py-8 text-center text-xs text-brand-300">
        Dijital Staj Otomasyonu — ders projesi
      </footer>
      <ChatWidget herkese={!user || user.role !== "ogrenci"} />
    </>
  );
}
