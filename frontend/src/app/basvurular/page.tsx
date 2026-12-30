"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Check, FilePlus2, RotateCcw } from "lucide-react";
import { Bolum } from "@/components/Bolum";
import { Yukleniyor, ErrorNote, btn, btnGhost, useUser } from "@/components/Shell";
import { StatusBadge } from "@/components/StatusBadge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { api, type ApplicationDetail, type DocType, type OgrenciPanel } from "@/lib/api";
import { demoBasvuru } from "@/lib/demo";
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
    <div className="bolumler">
      <div>
        <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-4">
          <h1 className="baslik">Staj bilgileri</h1>
          <Link href="/basvurular/yeni" className={cn(btn, a ? "hidden sm:inline-flex" : "w-full sm:w-auto")}><FilePlus2 aria-hidden /> Staj başvurusu yap</Link>
        </div>
        <div className="mt-[clamp(1.75rem,4vw,3.5rem)] grid gap-x-[clamp(2rem,6vw,7rem)] gap-y-10 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
          <section aria-labelledby="yapilacak">
            <h2 id="yapilacak" className="text-muted-foreground">Şimdi yapılacak</h2>
            <ul className="mt-2 max-w-[38ch] space-y-3 text-[clamp(1.25rem,1.05rem+1vw,1.875rem)] leading-snug font-semibold tracking-tight">
              {p.yapilacaklar.map((t) => <li key={t}>{t}</li>)}
            </ul>
          </section>
          <section aria-labelledby="tarihler">
            <h2 id="tarihler" className="text-muted-foreground">Önemli tarihler</h2>
            <ul className="mt-2 space-y-2.5">
              {p.onemli_tarihler.map((t) => (
                <li key={t.ad} className="flex flex-wrap justify-between gap-x-4">
                  <span>{t.ad}</span>
                  <span className="font-semibold whitespace-nowrap tabular-nums">{trDay(t.tarih)}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>

      {a ? <Durum a={a} sicil={p.sicil_fisi_alindi} /> : (
        <Bolum baslik="Henüz staj başvurunuz yok">
          <p className="max-w-prose text-muted-foreground">Başvuru yapınca süreç adımları burada görünür. Sorularınızı sağ alttaki staj asistanına yazabilirsiniz.</p>
        </Bolum>
      )}

      <Bolum baslik={<>Son bildirimler {p.okunmamis > 0 && <Badge className="bg-rose-700 align-middle text-white">{p.okunmamis} yeni</Badge>}</>}
             eylem={<Link href="/basvurular/bildirimler" className="font-medium text-primary underline-offset-4 hover:underline">Tüm bildirimler</Link>}>
        {p.son_bildirimler.length === 0 ? (
          <p className="text-muted-foreground">Henüz bildirim yok.</p>
        ) : (
          <ul className="space-y-3.5">
            {p.son_bildirimler.map((n) => (
              <li key={n.id} className="flex flex-wrap items-baseline justify-between gap-x-6">
                <p className={n.read_at ? "" : "font-semibold"}>{n.subject}</p>
                <p className="text-sm text-muted-foreground">{trDate(n.created_at)}</p>
              </li>
            ))}
          </ul>
        )}
      </Bolum>
      {p.basvuru_sayisi > 1 && <Gecmis />}
      {a && <DemoSifirla />}
    </div>
  );
}

/** Yalnız demo öğrenci: başvuruları silip yeni başvuru sayfasını açar. */
function DemoSifirla() {
  const router = useRouter();
  const user = useUser();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  if (!demoBasvuru(user?.email)) return null;

  async function sifirla() {
    if (!confirm("Demo öğrencinin tüm başvuruları, belgeleri ve bildirimleri kalıcı olarak silinecek. Sıfırlansın mı?")) return;
    setBusy(true);
    setError(null);
    try {
      await api.demoSifirla();
      router.push("/basvurular/yeni");
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }

  return (
    <Bolum baslik="Demoyu baştan dene">
      <p className="max-w-prose text-muted-foreground">Demo öğrencinin başvurularını siler ve yeni başvuru sayfasını açar.</p>
      <Button variant="outline" size="lg" className="mt-4 w-full sm:w-auto" disabled={busy} onClick={sifirla}>
        <RotateCcw aria-hidden /> {busy ? "Sıfırlanıyor…" : "Demoyu sıfırla"}
      </Button>
      <ErrorNote message={error} />
    </Bolum>
  );
}

function Durum({ a, sicil }: { a: ApplicationDetail; sicil: boolean }) {
  const step = SUREC.findIndex((s) => s.durumlar.includes(a.status));
  const required: DocType[] = a.ucretli ? ["EK1", "EK2", "EXCEL"] : ["EK1"];
  const at = (s: string) => a.history.find((h) => h.new_status === s)?.created_at;
  const bitti = a.status === "TAMAMLANDI";

  return (
    <>
      <section aria-labelledby="surec">
        <div className="mb-6 flex flex-wrap items-center gap-x-4 gap-y-2">
          <h2 id="surec" className="ara-baslik">{a.donem} yaz stajı ({a.ucretli ? "ücretli" : "ücretsiz"})</h2>
          <StatusBadge status={a.status} />
        </div>
        <Ilerleme step={step} bitti={bitti} />
        <div className="hidden lg:block"><Adimlar step={step} bitti={bitti} /></div>
        <details className="group mt-3 lg:hidden">
          <summary className="cursor-pointer list-none py-2 font-medium text-primary [&::-webkit-details-marker]:hidden">
            <span className="group-open:hidden">Tüm adımları göster</span><span className="hidden group-open:inline">Adımları gizle</span>
          </summary>
          <div className="mt-3"><Adimlar step={step} bitti={bitti} /></div>
        </details>
      </section>

      <Bolum baslik="Başvurunun durumu"
             eylem={<Link href={`/basvurular/${a.id}`} className={`${btnGhost} mt-2 w-full sm:w-auto`}>Başvuru ayrıntısını aç</Link>}>
        <dl className="grid gap-x-12 gap-y-7 sm:grid-cols-2 xl:grid-cols-3">
          <Bilgi ad="Firma">
            <p className="font-semibold">{a.firma_adi || "Girilmedi"}</p>
            {a.baslama_tarihi && a.bitis_tarihi && <p>{trDay(a.baslama_tarihi)} – {trDay(a.bitis_tarihi)}</p>}
          </Bilgi>
          <Bilgi ad="Başvuru evrakı">
            <ul>
              {required.map((t) => {
                const has = a.documents.some((d) => d.doc_type === t);
                return <li key={t} className={has ? "" : "font-semibold text-rose-800 dark:text-rose-200"}>{DOC[t].label}: {has ? "yüklendi" : "eksik"}</li>;
              })}
            </ul>
          </Bilgi>
          <Bilgi ad="Komisyon ve büro">
            <p>{at("ONAYLANDI") ? `Onaylandı (${trDate(at("ONAYLANDI")!)})` : "Komisyon onayı bekleniyor."}</p>
            {at("BUROYA_GONDERILDI") && <p>Staj bürosuna gönderildi ({trDate(at("BUROYA_GONDERILDI")!)})</p>}
          </Bilgi>
          <Bilgi ad="Sigorta ve okul onayı">
            <p>
              {at("OKUL_ONAYI_VERILDI")
                ? "Okul onay belgesi hazır. İşe başlamadan e-Devlet'ten SGK girişinizi kontrol edin."
                : "Staj bürosu sigorta girişini yapınca okul onay belgesi yüklenir."}
            </p>
          </Bilgi>
          <Bilgi ad="Staj defteri">
            <p>{a.defter ? `${STATUS[a.status].label}: sürüm ${a.defter.version}, ${a.defter.sayfa_sayisi} sayfa` : "Staj bitince yüklenecek."}</p>
            {a.defter?.acik_talep && <p className="font-semibold text-rose-800 dark:text-rose-200">Düzeltilecek sayfalar: {a.defter.acik_talep.sayfalar.join(", ")}</p>}
          </Bilgi>
          <Bilgi ad="Sicil fişi ve tamamlanma">
            <p>{sicil ? "Sicil fişi yüklendi." : "Sicil fişi staj bitince yüklenecek."}</p>
            <p>{bitti ? "Staj tamamlandı; danışmanınızın not girişi bekleniyor." : "Süreç devam ediyor."}</p>
          </Bilgi>
        </dl>
      </Bolum>
    </>
  );
}

function Bilgi({ ad, children }: { ad: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="text-sm text-muted-foreground">{ad}</dt>
      <dd className="mt-1">{children}</dd>
    </div>
  );
}

function Gecmis() {
  const [apps, setApps] = useState<Awaited<ReturnType<typeof api.list>> | null>(null);
  useEffect(() => { api.list().then(setApps).catch(() => setApps([])); }, []);
  if (!apps) return null;
  return (
    <Bolum baslik="Tüm başvurularım">
      <ul className="divide-y">
        {apps.map((x) => (
          <li key={x.id}>
            <Link href={`/basvurular/${x.id}`} className="group flex flex-wrap items-center justify-between gap-x-6 gap-y-1.5 py-3.5">
              <span>
                <span className="font-medium underline-offset-4 group-hover:underline">{x.donem}, {x.firma_adi || "firma girilmedi"}</span>
                <span className="block text-sm text-muted-foreground">Son güncelleme {trDate(x.updated_at)}</span>
              </span>
              <StatusBadge status={x.status} />
            </Link>
          </li>
        ))}
      </ul>
    </Bolum>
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
