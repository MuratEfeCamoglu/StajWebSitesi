"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  BadgeCheck, Bot, ChartBar, FileWarning, FileSearch, MessageCircleQuestion, NotebookPen, Send, Stamp, type LucideIcon,
} from "lucide-react";
import { DurumGrafigi } from "@/components/DurumGrafigi";
import { ErrorNote, Yukleniyor } from "@/components/Shell";
import { BentoCard, BentoGrid, type Tone } from "@/components/ui/bento-grid";
import { NumberTicker } from "@/components/ui/number-ticker";
import { api, type KomisyonPanel } from "@/lib/api";

/** Komisyon ana paneli (§3.5): bekleyen işler tek bakışta, her kutu ilgili listeye götürür. */
export default function KomisyonAna() {
  const [p, setP] = useState<KomisyonPanel | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api.panelKomisyon().then(setP).catch((e) => setError(e.message)); }, []);

  if (error) return <ErrorNote message={error} />;
  if (!p) return <Yukleniyor />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-3xl font-extrabold tracking-tight">Komisyon paneli</h1>
        {p.okunmamis > 0 && (
          <Link href="/komisyon/bildirimler" className="text-sm font-medium underline underline-offset-4">{p.okunmamis} okunmamış bildirim</Link>
        )}
      </div>

      <BentoGrid className="grid-cols-2">
        <Kutu buyuk n={p.bekleyen_inceleme} label="İnceleme bekleyen" hint="EK-1 yüklendi, karar verilmedi" Icon={FileSearch}
              href="/komisyon/basvurular?sekme=karar" tone="murekkep" className="col-span-2 lg:row-span-2" />
        <Kutu n={p.eksik_evrak} label="Eksik evrak" hint="Taslak, hatalı ya da düzeltmede" Icon={FileWarning}
              href="/komisyon/basvurular?sekme=hepsi" tone="pembe" className="lg:col-span-2" />
        <Kutu n={p.buroya_gonderilecek} label="Büroya gönderilecek" hint="Onaylandı, Excel bekliyor" Icon={Send}
              href="/komisyon/basvurular?sekme=onayli" tone="sari" className="lg:col-span-2" />
        <Kutu n={p.okul_onayi_bekleyen} label="Okul onayı bekleyen" hint="Büroya gönderildi" Icon={Stamp}
              href="/komisyon/basvurular?sekme=buro" tone="mavi" className="lg:col-span-2" />
        <Kutu n={p.defter_bekleyen} label="Defter incelemesi" hint="Öğrenci defter yükledi" Icon={NotebookPen}
              href="/komisyon/basvurular?sekme=defter" tone="mavi" className="lg:col-span-2" />

        <BentoCard title="Durumlara göre başvurular" Icon={ChartBar} className="col-span-2 lg:col-span-4 lg:row-span-3"
                   action={<Link href="/komisyon/basvurular" className="shrink-0 text-sm font-medium whitespace-nowrap underline underline-offset-4">Tümü</Link>}>
          <p className="mb-3 text-sm text-muted-foreground">Toplam {p.toplam} başvuru</p>
          {p.toplam === 0 ? <p className="text-sm">Henüz başvuru yok.</p> : <DurumGrafigi durumlar={p.durumlar} />}
        </BentoCard>
        <Kutu n={p.tamamlanmaya_hazir} label="Tamamlanmaya hazır" hint="Defter kabul edildi, sicil fişi var" Icon={BadgeCheck}
              href="/komisyon/basvurular?sekme=hazir" tone="sari" className="lg:col-span-2" />
        <Kutu n={p.chat_bekleyen} label="Yanıt bekleyen soru" hint="Chatbot yanıtlayamadı" Icon={MessageCircleQuestion}
              href="/komisyon/sorular" tone="pembe" className="lg:col-span-2" />
        <Kutu n={p.chat_inceleme} label="İncelenecek bot yanıtı" hint="Chatbot yanıtı onay bekliyor" Icon={Bot}
              href="/komisyon/sorular?sekme=inceleme" tone="mavi" className="col-span-2 lg:col-span-2" />
      </BentoGrid>
    </div>
  );
}

/** İş varsa renkli, yoksa beyaz: göz doğrudan bekleyen işe gider. */
function Kutu({ n, label, hint, href, Icon, tone, buyuk = false, className }: {
  n: number; label: string; hint: string; href: string; Icon: LucideIcon; tone: Tone; buyuk?: boolean; className?: string;
}) {
  return (
    <BentoCard tone={n > 0 ? tone : "beyaz"} className={`justify-between gap-3 p-4 transition-shadow sm:gap-4 sm:p-5 hover:ring-2 hover:ring-primary has-[a:focus-visible]:ring-2 has-[a:focus-visible]:ring-ring ${className}`}>
      <div className="flex items-start justify-between gap-3">
        <h2 className={buyuk ? "text-lg font-semibold sm:text-xl" : "text-sm leading-snug font-semibold sm:text-base"}>
          <Link href={href} className="after:absolute after:inset-0 after:rounded-3xl focus-visible:outline-none">{label}</Link>
        </h2>
        <Icon className={buyuk ? "size-6 shrink-0 opacity-70 sm:size-7" : "size-4.5 shrink-0 opacity-70 sm:size-5"} aria-hidden />
      </div>
      <div className={buyuk ? "flex items-end justify-between gap-4 lg:block" : "flex flex-col gap-1 sm:flex-row sm:items-end sm:justify-between sm:gap-3"}>
        <NumberTicker value={n} className={`font-extrabold leading-none tracking-tight ${buyuk ? "text-6xl sm:text-8xl lg:text-9xl" : "text-3xl sm:text-4xl"}`} />
        <p className={buyuk ? "text-right text-sm lg:mt-3 lg:text-left lg:text-base" : "text-xs opacity-80 sm:text-right sm:text-sm"}>{hint}</p>
      </div>
    </BentoCard>
  );
}
