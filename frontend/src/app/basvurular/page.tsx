"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ErrorNote, btn } from "@/components/Shell";
import { StatusBadge } from "@/components/StatusBadge";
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
  if (!p) return <p className="text-sm text-slate-500">Yükleniyor…</p>;
  const a = p.basvuru;

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Staj bilgileri</h1>
          <p className="mt-1 text-sm text-slate-600">Staj sürecinizin güncel durumu, yapmanız gerekenler ve bildirimleriniz.</p>
        </div>
        <Link href="/basvurular/yeni" className={btn}>Staj başvurusu yap</Link>
      </div>

      <section aria-labelledby="yapilacak" className="rounded-lg border border-slate-300 bg-white p-5">
        <h2 id="yapilacak" className="text-sm font-semibold uppercase tracking-wide text-slate-500">Şimdi yapılacak</h2>
        <ul className="mt-2 space-y-1.5">
          {p.yapilacaklar.map((t) => <li key={t} className="text-slate-900">{t}</li>)}
        </ul>
      </section>

      {a ? <Durum a={a} sicil={p.sicil_fisi_alindi} /> : (
        <p className="rounded-lg border border-dashed border-slate-300 p-6 text-center text-sm text-slate-600">
          Henüz staj başvurunuz yok. Başvuru öncesi soruların için sağ alttaki staj asistanına yazabilirsiniz.
        </p>
      )}

      <div className="grid gap-6 md:grid-cols-2">
        <section aria-labelledby="tarihler">
          <h2 id="tarihler" className="font-semibold">Önemli tarihler</h2>
          <ul className="mt-3 divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white shadow-sm">
            {p.onemli_tarihler.map((t) => (
              <li key={t.ad} className="flex justify-between gap-3 px-4 py-2 text-sm">
                <span className="text-slate-600">{t.ad}</span>
                <span className="whitespace-nowrap font-medium tabular-nums">{trDay(t.tarih)}</span>
              </li>
            ))}
          </ul>
        </section>
        <section aria-labelledby="sonbildirim">
          <div className="flex items-baseline justify-between">
            <h2 id="sonbildirim" className="font-semibold">
              Son bildirimler
              {p.okunmamis > 0 && <span className="ml-2 rounded-full bg-rose-600 px-2 py-0.5 text-xs text-white">{p.okunmamis} yeni</span>}
            </h2>
            <Link href="/basvurular/bildirimler" className="text-sm text-slate-500 hover:text-slate-900">Tümü →</Link>
          </div>
          {p.son_bildirimler.length === 0 ? (
            <p className="mt-3 text-sm text-slate-500">Henüz bildirim yok.</p>
          ) : (
            <ul className="mt-3 divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white shadow-sm">
              {p.son_bildirimler.map((n) => (
                <li key={n.id} className="px-4 py-2 text-sm">
                  <p className={n.read_at ? "text-slate-700" : "font-medium text-slate-900"}>{n.subject}</p>
                  <p className="text-xs text-slate-500">{trDate(n.created_at)}</p>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      {p.basvuru_sayisi > 1 && <Gecmis />}
    </div>
  );
}

function Durum({ a, sicil }: { a: ApplicationDetail; sicil: boolean }) {
  const step = SUREC.findIndex((s) => s.durumlar.includes(a.status));
  const required: DocType[] = a.ucretli ? ["EK1", "EK2", "EXCEL"] : ["EK1"];
  const hatali = a.son_denetim?.results.filter((r) => r.verdict === "yanlış") ?? [];
  const at = (s: string) => a.history.find((h) => h.new_status === s)?.created_at;

  return (
    <section aria-labelledby="durum" className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="durum" className="font-semibold">
          {a.donem} yaz stajı <span className="font-normal text-slate-500">· {a.ucretli ? "ücretli" : "ücretsiz"}</span>
        </h2>
        <div className="flex items-center gap-3">
          <StatusBadge status={a.status} />
          <Link href={`/basvurular/${a.id}`} className="text-sm underline underline-offset-4">Başvuru ayrıntısı</Link>
        </div>
      </div>

      <ol className="grid gap-2 sm:grid-cols-7" aria-label="Süreç adımları">
        {SUREC.map((s, i) => (
          <li key={s.ad} aria-current={i === step ? "step" : undefined}
              className={`rounded-md border px-2 py-2 text-xs leading-snug ${i < step || a.status === "TAMAMLANDI"
                ? "border-emerald-300 bg-emerald-50 text-emerald-900"
                : i === step ? "border-brand-700 bg-brand-700 text-white" : "border-slate-200 bg-white text-slate-400"}`}>
            <span className="tabular-nums">{i + 1}.</span> {s.ad}
          </li>
        ))}
      </ol>

      <dl className="grid gap-x-6 gap-y-3 rounded-xl border border-slate-200 bg-white shadow-sm p-5 text-sm sm:grid-cols-2">
        <Satir ad="Firma">{a.firma_adi || "—"}</Satir>
        <Satir ad="Staj tarihleri">
          {a.baslama_tarihi && a.bitis_tarihi ? `${trDay(a.baslama_tarihi)} – ${trDay(a.bitis_tarihi)}` : "—"}
        </Satir>
        <Satir ad="Başvuru evrakı">
          <ul>
            {required.map((t) => {
              const has = a.documents.some((d) => d.doc_type === t);
              return <li key={t} className={has ? "" : "text-amber-700"}>{DOC[t].label}: {has ? "yüklendi" : "eksik"}</li>;
            })}
          </ul>
          {hatali.length > 0 && (
            <p className="mt-1 text-rose-700">Ön denetimde {hatali.length} hatalı madde: {hatali.map((r) => r.rule_no).join(", ")}</p>
          )}
        </Satir>
        <Satir ad="Komisyon onayı / büro">
          {at("ONAYLANDI") ? `Onaylandı (${trDate(at("ONAYLANDI")!)})` : "Bekleniyor"}
          {at("BUROYA_GONDERILDI") && <span className="block">Staj bürosuna gönderildi ({trDate(at("BUROYA_GONDERILDI")!)})</span>}
        </Satir>
        <Satir ad="Sigorta / okul onayı">
          {at("OKUL_ONAYI_VERILDI")
            ? "Okul onay belgesi hazır. İşe başlamadan e-Devlet'ten SGK girişinizi kontrol edin."
            : "Staj bürosu sigorta girişini yapınca okul onay belgesi yüklenir."}
        </Satir>
        <Satir ad="Staj defteri">
          {a.defter
            ? `${STATUS[a.status].label} · sürüm ${a.defter.version}, ${a.defter.sayfa_sayisi} sayfa`
              + (a.defter.acik_talep ? ` · düzeltilecek sayfalar: ${a.defter.acik_talep.sayfalar.join(", ")}` : "")
            : "Staj bitince yüklenecek."}
        </Satir>
        <Satir ad="Sicil fişi">
          {sicil ? "Komisyona ulaştı, arşivlendi." : "Firma mühürlü zarfla elden teslim eder; henüz arşive eklenmedi."}
        </Satir>
        <Satir ad="Tamamlanma / danışman">
          {a.status === "TAMAMLANDI" ? "Staj tamamlandı; danışmanınızın not girişi bekleniyor." : "Süreç devam ediyor."}
        </Satir>
      </dl>
    </section>
  );
}

function Satir({ ad, children }: { ad: string; children: React.ReactNode }) {
  return (
    <div>
      <dt className="text-xs font-medium uppercase tracking-wide text-slate-500">{ad}</dt>
      <dd className="mt-0.5 text-slate-900">{children}</dd>
    </div>
  );
}

function Gecmis() {
  const [apps, setApps] = useState<Awaited<ReturnType<typeof api.list>> | null>(null);
  useEffect(() => { api.list().then(setApps).catch(() => setApps([])); }, []);
  if (!apps) return null;
  return (
    <section aria-labelledby="tumu">
      <h2 id="tumu" className="font-semibold">Tüm başvurularım</h2>
      <ul className="mt-3 divide-y divide-slate-200 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        {apps.map((x) => (
          <li key={x.id}>
            <Link href={`/basvurular/${x.id}`} className="flex items-center justify-between px-4 py-3 hover:bg-slate-50">
              <span>
                {x.donem} · {x.firma_adi || "firma girilmedi"}
                <span className="block text-xs text-slate-500">Son güncelleme {trDate(x.updated_at)}</span>
              </span>
              <StatusBadge status={x.status} />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
