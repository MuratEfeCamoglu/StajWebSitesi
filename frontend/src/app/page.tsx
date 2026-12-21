"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ChatWidget } from "@/components/ChatWidget";
import { api, homeFor, token, type Bilgi, type User } from "@/lib/api";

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

const kart = "rounded-xl border border-stone-200 bg-white p-5";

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
      <header className="border-b border-stone-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-5 py-3">
          <span className="font-semibold tracking-tight">BAÜN Bilgisayar Müh. · Staj</span>
          <nav className="flex items-center gap-5 text-sm">
            {[["#surec", "Süreç"], ["#belgeler", "Belgeler"], ["#kurallar", "Kurallar"], ["#sss", "SSS"]].map(([h, l]) => (
              <a key={h} href={h} className="hidden text-stone-500 hover:text-stone-900 sm:inline">{l}</a>
            ))}
            {user ? (
              <Link href={homeFor(user.role)} className="font-medium text-stone-900">Panelim ({user.ad_soyad})</Link>
            ) : (
              <Link href="/giris" className="font-medium text-stone-900">Giriş yap</Link>
            )}
          </nav>
        </div>
      </header>

      <main className="mx-auto w-full max-w-5xl flex-1 space-y-14 px-5 py-10">
        <section className="grid gap-8 md:grid-cols-[1.4fr_1fr] md:items-center">
          <div className="space-y-4">
            <h1 className="text-3xl font-semibold tracking-tight">Zorunlu staj: bilmeniz gereken her şey</h1>
            <p className="text-stone-600">
              Toplam <strong>40 iş günü</strong>: her biri 20 iş günü olan 2 staj. Kurallar, formlar, tarihler ve sık
              sorulan sorular bu sayfada; giriş gerekmez. Sağ alttaki asistana da sorabilirsiniz.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link href={basvuru}
                    className="rounded-md bg-stone-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-stone-700">
                Staj başvurusu yap
              </Link>
              <a href="#belgeler" className="rounded-md border border-stone-300 px-4 py-2.5 text-sm font-medium hover:bg-stone-100">
                Formları indir
              </a>
            </div>
            <p className="text-xs text-stone-500">Başvuru, takip ve defter yükleme için okul e-postanızla giriş yapmanız istenir.</p>
          </div>
          <ul className={`${kart} space-y-3`} aria-label="Önemli tarihler">
            {TARIHLER.map(([t, a]) => (
              <li key={a}>
                <p className="text-sm font-semibold">{t}</p>
                <p className="text-sm text-stone-500">{a}</p>
              </li>
            ))}
          </ul>
        </section>

        <section id="surec" className="scroll-mt-20 space-y-4">
          <h2 className="text-xl font-semibold tracking-tight">Adım adım süreç</h2>
          <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {ADIMLAR.map(([b, a], i) => (
              <li key={b} className={kart}>
                <p className="text-xs font-semibold text-stone-400">{i + 1}. adım</p>
                <p className="mt-1 font-medium">{b}</p>
                <p className="mt-1 text-sm text-stone-600">{a}</p>
              </li>
            ))}
          </ol>
        </section>

        {hata && <p className="rounded-md bg-red-50 px-4 py-3 text-sm text-red-800">Bilgiler yüklenemedi: {hata}</p>}
        {!bilgi && !hata && <p className="text-sm text-stone-500">Yükleniyor…</p>}

        {bilgi && (
          <>
            <section id="belgeler" className="scroll-mt-20 space-y-4">
              <h2 className="text-xl font-semibold tracking-tight">Belgeler ve formlar</h2>
              <ul className="grid gap-3 sm:grid-cols-2">
                {bilgi.belgeler.map((b) => (
                  <li key={b.dosya}>
                    <a href={api.belgeUrl(b.dosya)}
                       className="flex items-center justify-between gap-3 rounded-lg border border-stone-200 bg-white px-4 py-3 text-sm hover:border-stone-400">
                      <span>{b.ad}</span>
                      <span className="shrink-0 rounded bg-stone-100 px-2 py-0.5 text-xs uppercase text-stone-500">
                        {b.dosya.split(".").pop()}
                      </span>
                    </a>
                  </li>
                ))}
              </ul>
              <p className="text-xs text-stone-500">
                Kaynak: ceng.balikesir.edu.tr/staj. Resmî sayfadaki güncel sürüm esastır.
              </p>
            </section>

            <section id="kurallar" className="scroll-mt-20 space-y-4">
              <h2 className="text-xl font-semibold tracking-tight">Kurallar</h2>
              <div className="space-y-3">
                {bolumler(bilgi.yonerge).map((b, i) => (
                  <details key={b.baslik} open={i === 0} className={`${kart} group`}>
                    <summary className="cursor-pointer font-medium">{b.baslik}</summary>
                    {b.paragraf.map((p) => <p key={p} className="mt-2 text-sm text-stone-600">{p}</p>)}
                    <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm text-stone-700">
                      {b.maddeler.map((m) => <li key={m}>{m}</li>)}
                    </ul>
                  </details>
                ))}
              </div>
            </section>

            <section id="sss" className="scroll-mt-20 space-y-4">
              <h2 className="text-xl font-semibold tracking-tight">Sık sorulan sorular</h2>
              <div className="divide-y divide-stone-200 rounded-xl border border-stone-200 bg-white">
                {bilgi.sss.map((q) => (
                  <details key={q.soru} className="px-5 py-3">
                    <summary className="cursor-pointer text-sm font-medium">{q.soru}</summary>
                    <p className="mt-2 text-sm text-stone-600">{q.yanit}</p>
                  </details>
                ))}
              </div>
            </section>

            <section className="grid gap-4 md:grid-cols-2">
              <div className={kart}>
                <h2 className="font-semibold">Takvim ve tatiller</h2>
                <p className="mt-2 whitespace-pre-line text-sm text-stone-600">{bilgi.takvim}</p>
              </div>
              <div className={kart}>
                <h2 className="font-semibold">İletişim</h2>
                <ul className="mt-2 space-y-1.5 text-sm text-stone-600">
                  <li>Staj komisyonu: Hüseyin Güneş, Hüseyin Ezirmik</li>
                  <li>SGK / sigorta: <a className="underline" href="mailto:mfstaj@balikesir.edu.tr">mfstaj@balikesir.edu.tr</a></li>
                  <li>Asistanın yanıtlayamadığı sorular, giriş yaptıysanız komisyona iletilir.</li>
                </ul>
              </div>
            </section>
          </>
        )}
      </main>
      <footer className="border-t border-stone-200 py-6 text-center text-xs text-stone-400">
        Dijital Staj Otomasyonu — ders projesi
      </footer>
      <ChatWidget herkese={!user || user.role !== "ogrenci"} />
    </>
  );
}
