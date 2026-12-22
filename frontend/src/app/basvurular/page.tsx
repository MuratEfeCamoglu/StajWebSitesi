"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  Bell, Building2, CalendarClock, Check, FilePlus2, FileStack, FileText, GraduationCap, ListChecks, NotebookPen, Route, ShieldCheck, Stamp,
} from "lucide-react";
import { Yukleniyor, ErrorNote, btn, btnGhost } from "@/components/Shell";
import { StatusBadge } from "@/components/StatusBadge";
import { Badge } from "@/components/ui/badge";
import { BentoCard, BentoGrid } from "@/components/ui/bento-grid";
import { cn } from "@/lib/utils";
import { api, type ApplicationDetail, type DocType, type OgrenciPanel } from "@/lib/api";
import { DOC, STATUS, SUREC, trDate, trDay } from "@/lib/labels";

/** Öğrenci ana sayfası "Staj Bilgileri" (gereksinim §3.2): staj sürecinin tamamı tek ekranda. */
export default function StajBilgileri() {
  const [p, setP] = useState<OgrenciPanel | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.panelOgrenci().then(setP).catch((e) => setError(e.message));
  }, []);

  if (error) return <ErrorNote message={error} />;
  if (!p) return <Yukleniyor />;
  const a = p.basvuru;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-3xl font-extrabold tracking-tight">Staj bilgileri</h1>
        <Link href="/basvurular/yeni" className={cn(btn, a ? "hidden sm:inline-flex" : "w-full sm:w-auto")}><FilePlus2 aria-hidden /> Staj başvurusu yap</Link>
      </div>

      <BentoGrid>
        <BentoCard tone="murekkep" title="Şimdi yapılacak" Icon={ListChecks} className="sm:col-span-2 lg:col-span-4">
          <ul className="space-y-1.5 text-base font-medium leading-snug sm:text-lg">
            {p.yapilacaklar.map((t) => <li key={t}>{t}</li>)}
          </ul>
        </BentoCard>
        <BentoCard tone="sari" title="Önemli tarihler" Icon={CalendarClock} className="order-1 sm:col-span-2 lg:order-none lg:col-span-2">
          <ul className="space-y-2 text-sm">
            {p.onemli_tarihler.map((t) => (
              <li key={t.ad} className="flex justify-between gap-3">
                <span className="min-w-0">{t.ad}</span>
                <span className="whitespace-nowrap font-semibold tabular-nums">{trDay(t.tarih)}</span>
              </li>
            ))}
          </ul>
        </BentoCard>

        {a ? <Durum a={a} sicil={p.sicil_fisi_alindi} /> : (
          <BentoCard title="Henüz staj başvurunuz yok" Icon={FilePlus2} className="sm:col-span-2 lg:col-span-4">
            <p className="text-sm text-muted-foreground">Başvuru yapınca süreç adımları burada görünür. Sorularınızı sağ alttaki staj asistanına yazabilirsiniz.</p>
          </BentoCard>
        )}

        <BentoCard title={<>Son bildirimler{p.okunmamis > 0 && <Badge className="bg-rose-700 text-white">{p.okunmamis} yeni</Badge>}</>}
                   Icon={Bell} className={`order-2 sm:col-span-2 lg:order-none ${a && p.basvuru_sayisi < 2 ? "lg:col-span-6" : "lg:col-span-2"}`}
                   action={<Link href="/basvurular/bildirimler" className="text-sm text-muted-foreground hover:text-foreground">Tümü</Link>}>
          {p.son_bildirimler.length === 0 ? (
            <p className="text-sm text-muted-foreground">Henüz bildirim yok.</p>
          ) : (
            <ul className="divide-y text-sm">
              {p.son_bildirimler.map((n) => (
                <li key={n.id} className="py-2 first:pt-0 last:pb-0">
                  <p className={n.read_at ? "" : "font-semibold"}>{n.subject}</p>
                  <p className="text-xs text-muted-foreground">{trDate(n.created_at)}</p>
                </li>
              ))}
            </ul>
          )}
        </BentoCard>
        {p.basvuru_sayisi > 1 && <Gecmis />}
      </BentoGrid>
    </div>
  );
}

function Durum({ a, sicil }: { a: ApplicationDetail; sicil: boolean }) {
  const step = SUREC.findIndex((s) => s.durumlar.includes(a.status));
  const required: DocType[] = a.ucretli ? ["EK1", "EK2", "EXCEL"] : ["EK1"];
  const hatali = a.son_denetim?.results.filter((r) => r.verdict === "yanlış") ?? [];
  const eksik = required.some((t) => !a.documents.some((d) => d.doc_type === t));
  const at = (s: string) => a.history.find((h) => h.new_status === s)?.created_at;
  const bitti = a.status === "TAMAMLANDI";

  return (
    <>
      <BentoCard title={`${a.donem} yaz stajı (${a.ucretli ? "ücretli" : "ücretsiz"})`} Icon={Route} action={<StatusBadge status={a.status} />}
                 className="sm:col-span-2 lg:col-span-6">
        <Ilerleme step={step} bitti={bitti} />
        <div className="hidden lg:block"><Adimlar step={step} bitti={bitti} /></div>
        <details className="group mt-3 lg:hidden">
          <summary className="cursor-pointer list-none text-sm font-medium text-primary [&::-webkit-details-marker]:hidden">
            <span className="group-open:hidden">Tüm adımları göster</span><span className="hidden group-open:inline">Adımları gizle</span>
          </summary>
          <div className="mt-3"><Adimlar step={step} bitti={bitti} /></div>
        </details>
        <Link href={`/basvurular/${a.id}`} className={`${btnGhost} mt-5 w-full sm:w-auto sm:self-start`}>Başvuru ayrıntısını aç</Link>
      </BentoCard>

      <BentoCard title="Firma" Icon={Building2} className="lg:col-span-2">
        <p className="text-xl font-bold tracking-tight">{a.firma_adi || "Girilmedi"}</p>
        {a.baslama_tarihi && a.bitis_tarihi && (
          <p className="mt-1 text-sm text-muted-foreground">{trDay(a.baslama_tarihi)} – {trDay(a.bitis_tarihi)}</p>
        )}
      </BentoCard>
      <BentoCard tone={eksik || hatali.length > 0 ? "pembe" : "beyaz"} title="Başvuru evrakı" Icon={FileText} className="text-sm lg:col-span-2">
        <ul className="space-y-1">
          {required.map((t) => {
            const has = a.documents.some((d) => d.doc_type === t);
            return <li key={t} className={has ? "" : "font-semibold"}>{DOC[t].label}: {has ? "yüklendi" : "eksik"}</li>;
          })}
        </ul>
        {hatali.length > 0 && (
          <p className="mt-2 font-semibold">Ön denetimde {hatali.length} hatalı madde: {hatali.map((r) => r.rule_no).join(", ")}</p>
        )}
      </BentoCard>
      <BentoCard title="Komisyon ve büro" Icon={Stamp} className="text-sm lg:col-span-2">
        <p>{at("ONAYLANDI") ? `Onaylandı (${trDate(at("ONAYLANDI")!)})` : "Komisyon onayı bekleniyor."}</p>
        {at("BUROYA_GONDERILDI") && <p>Staj bürosuna gönderildi ({trDate(at("BUROYA_GONDERILDI")!)})</p>}
      </BentoCard>
      <BentoCard tone={at("OKUL_ONAYI_VERILDI") ? "mavi" : "beyaz"} title="Sigorta ve okul onayı" Icon={ShieldCheck} className="text-sm lg:col-span-2">
        <p>
          {at("OKUL_ONAYI_VERILDI")
            ? "Okul onay belgesi hazır. İşe başlamadan e-Devlet'ten SGK girişinizi kontrol edin."
            : "Staj bürosu sigorta girişini yapınca okul onay belgesi yüklenir."}
        </p>
      </BentoCard>
      <BentoCard tone={a.defter?.acik_talep ? "pembe" : "beyaz"} title="Staj defteri" Icon={NotebookPen} className="text-sm lg:col-span-2">
        <p>
          {a.defter ? `${STATUS[a.status].label}: sürüm ${a.defter.version}, ${a.defter.sayfa_sayisi} sayfa` : "Staj bitince yüklenecek."}
        </p>
        {a.defter?.acik_talep && <p className="font-semibold">Düzeltilecek sayfalar: {a.defter.acik_talep.sayfalar.join(", ")}</p>}
      </BentoCard>
      <BentoCard title="Sicil fişi ve tamamlanma" Icon={GraduationCap} className="text-sm lg:col-span-2">
        <p>{sicil ? "Sicil fişi komisyona ulaştı, arşivlendi." : "Sicil fişini firma mühürlü zarfla elden teslim eder; henüz arşive eklenmedi."}</p>
        <p className="mt-1">{bitti ? "Staj tamamlandı; danışmanınızın not girişi bekleniyor." : "Süreç devam ediyor."}</p>
      </BentoCard>
    </>
  );
}

function Gecmis() {
  const [apps, setApps] = useState<Awaited<ReturnType<typeof api.list>> | null>(null);
  useEffect(() => { api.list().then(setApps).catch(() => setApps([])); }, []);
  if (!apps) return null;
  return (
    <BentoCard title="Tüm başvurularım" Icon={FileStack} className="order-3 sm:col-span-2 lg:order-none lg:col-span-4">
      <ul className="divide-y text-sm">
        {apps.map((x) => (
          <li key={x.id}>
            <Link href={`/basvurular/${x.id}`} className="-mx-2 flex items-center justify-between gap-3 rounded-lg px-2 py-2.5 hover:bg-muted">
              <span>
                <span className="font-medium">{x.donem}, {x.firma_adi || "firma girilmedi"}</span>
                <span className="block text-xs text-muted-foreground">Son güncelleme {trDate(x.updated_at)}</span>
              </span>
              <StatusBadge status={x.status} />
            </Link>
          </li>
        ))}
      </ul>
    </BentoCard>
  );
}

/** Mobil özet: 7 parçalı ilerleme çubuğu, şu anki ve sıradaki adım. */
function Ilerleme({ step, bitti }: { step: number; bitti: boolean }) {
  const simdi = bitti ? SUREC.length - 1 : Math.max(step, 0);
  const sonraki = !bitti && simdi < SUREC.length - 1 ? SUREC[simdi + 1].ad : null;
  return (
    <div className="lg:hidden">
      <div className="flex gap-1" aria-hidden>
        {SUREC.map((s, i) => (
          <span key={s.ad} className={`h-2 flex-1 rounded-full ${i < simdi || bitti ? "bg-emerald-700" : i === simdi ? "bg-primary" : "bg-secondary"}`} />
        ))}
      </div>
      <p className="mt-3 text-sm text-muted-foreground">Adım {simdi + 1} / {SUREC.length}</p>
      <p className="text-lg font-semibold leading-snug">{bitti ? "Staj tamamlandı" : SUREC[simdi].ad}</p>
      {sonraki && <p className="mt-0.5 text-sm text-muted-foreground">Sıradaki: {sonraki}</p>}
    </div>
  );
}

function Adimlar({ step, bitti }: { step: number; bitti: boolean }) {
  return (
    <ol className="grid gap-3 lg:grid-cols-7 lg:gap-2" aria-label="Süreç adımları">
      {SUREC.map((s, i) => {
        const tamam = i < step || bitti;
        const simdi = i === step && !bitti;
        return (
          <li key={s.ad} aria-current={simdi ? "step" : undefined} className="flex items-center gap-3 lg:block">
            <span className="flex items-center gap-2">
              <span className={`grid size-8 shrink-0 place-items-center rounded-full text-sm font-semibold tabular-nums ${tamam
                ? "bg-emerald-700 text-white" : simdi ? "bg-primary text-primary-foreground ring-4 ring-nusha-mavi" : "bg-secondary text-muted-foreground"}`}>
                {tamam ? <Check className="size-4" aria-label="Tamamlandı" /> : i + 1}
              </span>
              {i < SUREC.length - 1 && (
                <span className={`hidden h-0.5 flex-1 lg:block ${tamam ? "bg-emerald-700" : "bg-secondary"}`} aria-hidden />
              )}
            </span>
            <span className={`text-sm leading-snug lg:mt-2 lg:block ${simdi ? "font-semibold" : tamam ? "" : "text-muted-foreground"}`}>{s.ad}</span>
          </li>
        );
      })}
    </ol>
  );
}
