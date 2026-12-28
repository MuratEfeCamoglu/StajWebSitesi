"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Bolum } from "@/components/Bolum";
import { DurumGrafigi } from "@/components/DurumGrafigi";
import { ErrorNote, Yukleniyor } from "@/components/Shell";
import { NumberTicker } from "@/components/ui/number-ticker";
import { api, type KomisyonPanel } from "@/lib/api";

/** Komisyon ana paneli (§3.5): bekleyen işler tek bakışta, her satır ilgili listeye götürür. */
export default function KomisyonAna() {
  const [p, setP] = useState<KomisyonPanel | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api.panelKomisyon().then(setP).catch((e) => setError(e.message)); }, []);

  if (error) return <ErrorNote message={error} />;
  if (!p) return <Yukleniyor />;

  return (
    <div className="bolumler">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="baslik">Komisyon paneli</h1>
        {p.okunmamis > 0 && (
          <Link href="/komisyon/bildirimler" className="text-sm font-medium underline underline-offset-4">{p.okunmamis} okunmamış bildirim</Link>
        )}
      </div>

      <div className="grid gap-x-[clamp(2.5rem,7vw,8rem)] gap-y-10 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">
        <Link href="/komisyon/basvurular?sekme=karar" className="group block lg:sticky lg:top-24 lg:self-start">
          <NumberTicker value={p.bekleyen_inceleme}
                        className="block text-[clamp(6rem,3rem+15vw,16rem)] leading-[0.8] font-bold tracking-tighter text-primary" />
          <h2 className="ara-baslik mt-6"><span className={p.bekleyen_inceleme > 0 ? "vurgu" : ""}>İnceleme bekleyen</span></h2>
          <p className="mt-1 text-muted-foreground underline-offset-4 group-hover:underline">EK-1 yüklendi, karar verilmedi</p>
        </Link>
        <ul className="divide-y">
          <Is n={p.eksik_evrak} label="Eksik evrak" hint="Taslak, hatalı ya da düzeltmede" href="/komisyon/basvurular?sekme=hepsi" />
          <Is n={p.buroya_gonderilecek} label="Büroya gönderilecek" hint="Onaylandı, Excel bekliyor" href="/komisyon/basvurular?sekme=onayli" />
          <Is n={p.okul_onayi_bekleyen} label="Okul onayı bekleyen" hint="Büroya gönderildi" href="/komisyon/basvurular?sekme=buro" />
          <Is n={p.defter_bekleyen} label="Defter incelemesi" hint="Öğrenci defter yükledi" href="/komisyon/basvurular?sekme=defter" />
          <Is n={p.tamamlanmaya_hazir} label="Tamamlanmaya hazır" hint="Defter kabul edildi, sicil fişi var" href="/komisyon/basvurular?sekme=hazir" />
          <Is n={p.chat_bekleyen} label="Yanıt bekleyen soru" hint="Chatbot yanıtlayamadı" href="/komisyon/sorular" />
          <Is n={p.chat_inceleme} label="İncelenecek bot yanıtı" hint="Chatbot yanıtı onay bekliyor" href="/komisyon/sorular?sekme=inceleme" />
        </ul>
      </div>

      <Bolum baslik="Durumlara göre başvurular" aciklama={`Toplam ${p.toplam} başvuru`}
             eylem={<Link href="/komisyon/basvurular" className="font-medium text-primary underline-offset-4 hover:underline">Tüm başvurular</Link>}>
        {p.toplam === 0 ? <p>Henüz başvuru yok.</p> : <DurumGrafigi durumlar={p.durumlar} />}
      </Bolum>
    </div>
  );
}

/** İş varsa sayı koyu, yoksa soluk: göz doğrudan bekleyen işe gider. */
function Is({ n, label, hint, href }: { n: number; label: string; hint: string; href: string }) {
  return (
    <li>
      <Link href={href} className="group grid grid-cols-[clamp(3.5rem,8vw,6rem)_minmax(0,1fr)] items-center py-3.5">
        <NumberTicker value={n} className={`text-[clamp(1.75rem,1.4rem+1.4vw,2.75rem)] leading-none font-bold tracking-tight ${n > 0 ? "" : "text-muted-foreground/60"}`} />
        <span className="flex flex-wrap items-baseline justify-between gap-x-6">
          <span className={`text-lg underline-offset-4 group-hover:underline ${n > 0 ? "font-semibold" : ""}`}>{label}</span>
          <span className="text-sm text-muted-foreground">{hint}</span>
        </span>
      </Link>
    </li>
  );
}
