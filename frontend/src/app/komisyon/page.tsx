"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ErrorNote } from "@/components/Shell";
import { api, type AppStatus, type KomisyonPanel } from "@/lib/api";
import { STATUS } from "@/lib/labels";

/** Komisyon ana paneli (§3.5): bekleyen işler tek bakışta, her kart ilgili listeye götürür. */
export default function KomisyonAna() {
  const [p, setP] = useState<KomisyonPanel | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api.panelKomisyon().then(setP).catch((e) => setError(e.message)); }, []);

  if (error) return <ErrorNote message={error} />;
  if (!p) return <p className="text-sm text-stone-500">Yükleniyor…</p>;

  const cards: { label: string; n: number; href: string; hint: string }[] = [
    { label: "İnceleme bekleyen", n: p.bekleyen_inceleme, href: "/komisyon/basvurular?sekme=karar", hint: "EK-1 yüklendi, karar verilmedi" },
    { label: "Eksik evrak", n: p.eksik_evrak, href: "/komisyon/basvurular?sekme=hepsi", hint: "Taslak, hatalı ya da düzeltmede" },
    { label: "Büroya gönderilecek", n: p.buroya_gonderilecek, href: "/komisyon/basvurular?sekme=onayli", hint: "Onaylandı, Excel bekliyor" },
    { label: "Okul onayı bekleyen", n: p.okul_onayi_bekleyen, href: "/komisyon/basvurular?sekme=buro", hint: "Büroya gönderildi" },
    { label: "Defter incelemesi", n: p.defter_bekleyen, href: "/komisyon/basvurular?sekme=defter", hint: "Öğrenci defter yükledi" },
    { label: "Tamamlanmaya hazır", n: p.tamamlanmaya_hazir, href: "/komisyon/basvurular?sekme=hazir", hint: "Defter kabul, sicil fişi var" },
    { label: "Yanıt bekleyen soru", n: p.chat_bekleyen, href: "/komisyon/sorular", hint: "Chatbot yanıtlayamadı" },
    { label: "İncelenecek bot yanıtı", n: p.chat_inceleme, href: "/komisyon/sorular", hint: "Chatbot yanıtı onay bekliyor" },
  ];
  const durumlar = (Object.entries(p.durumlar) as [AppStatus, number][]).filter(([, n]) => n > 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-xl font-semibold tracking-tight">Komisyon paneli</h1>
        <p className="text-sm text-stone-500">
          {p.toplam} başvuru{p.okunmamis > 0 && <> · <Link href="/komisyon/bildirimler" className="underline">{p.okunmamis} okunmamış bildirim</Link></>}
        </p>
      </div>

      <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((c) => (
          <li key={c.label}>
            <Link href={c.href}
                  className={`block rounded-lg border bg-white p-4 hover:border-stone-400 ${c.n > 0 ? "border-stone-300" : "border-stone-200"}`}>
              <span className={`block text-2xl font-semibold tabular-nums ${c.n > 0 ? "text-stone-900" : "text-stone-300"}`}>{c.n}</span>
              <span className="block text-sm font-medium text-stone-800">{c.label}</span>
              <span className="block text-xs text-stone-500">{c.hint}</span>
            </Link>
          </li>
        ))}
      </ul>

      <section aria-labelledby="durumlar" className="rounded-lg border border-stone-200 bg-white p-4">
        <h2 id="durumlar" className="font-semibold">Durumlara göre başvurular</h2>
        {durumlar.length === 0 ? (
          <p className="mt-2 text-sm text-stone-500">Henüz başvuru yok.</p>
        ) : (
          <dl className="mt-3 grid gap-x-6 gap-y-1 text-sm sm:grid-cols-2">
            {durumlar.map(([s, n]) => (
              <div key={s} className="flex justify-between border-b border-stone-100 py-1">
                <dt className="text-stone-600">{STATUS[s].label}</dt>
                <dd className="tabular-nums font-medium">{n}</dd>
              </div>
            ))}
          </dl>
        )}
        <Link href="/komisyon/basvurular" className="mt-3 inline-block text-sm underline">Tüm başvurular →</Link>
      </section>
    </div>
  );
}
