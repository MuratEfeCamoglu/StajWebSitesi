"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { ErrorNote, btn, btnGhost, input } from "@/components/Shell";
import { StatusBadge } from "@/components/StatusBadge";
import { api, type ApplicationDetail, type DocType, type DocumentInfo, type RuleResult } from "@/lib/api";
import { DEFTER_STAGE, DOC, REVIEWABLE, STATUS, VERDICT, trDate, trDay } from "@/lib/labels";

export default function KomisyonDetay() {
  const { id } = useParams<{ id: string }>();
  const appId = Number(id);
  const [app, setApp] = useState<ApplicationDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => api.get(appId).then(setApp).catch((e) => setError(e.message)), [appId]);
  useEffect(() => { load(); }, [load]);

  if (error && !app) return <ErrorNote message={error} />;
  if (!app) return <p className="text-sm text-slate-500">Yükleniyor…</p>;

  const update = (a: ApplicationDetail) => { setError(null); setApp(a); };

  return (
    <div className="space-y-5">
      <div>
        <Link href="/komisyon/basvurular" className="text-sm text-slate-500 hover:text-slate-900">← Başvurular</Link>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">{app.ogrenci.ad_soyad}</h1>
            <p className="text-sm text-slate-500">
              <span className="tabular-nums">{app.ogrenci.ogrenci_no}</span> · {app.ogrenci.email} · {app.donem} ·{" "}
              {app.ucretli ? "ücretli" : "ücretsiz"}
            </p>
            {app.firma_adi && (
              <p className="text-sm text-slate-600">
                {app.firma_adi}
                {app.baslama_tarihi && app.bitis_tarihi && <> · {trDay(app.baslama_tarihi)} – {trDay(app.bitis_tarihi)}</>}
              </p>
            )}
          </div>
          <StatusBadge status={app.status} />
        </div>
      </div>
      <ErrorNote message={error} />

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
        <DocViewer app={app} />
        <div className="space-y-5">
          {(DEFTER_STAGE.has(app.status) || app.status === "DEFTER_KABUL_EDILDI" || app.status === "TAMAMLANDI") && (
            <DefterPanel app={app} onDone={update} onReload={load} onError={setError} />
          )}
          <DecisionPanel app={app} onDone={update} onError={setError} />
          <AuditPanel app={app} onRerun={load} onError={setError} />
          <History app={app} />
        </div>
      </div>
    </div>
  );
}

function latestByType(docs: DocumentInfo[]): Partial<Record<DocType, DocumentInfo>> {
  const out: Partial<Record<DocType, DocumentInfo>> = {};
  for (const d of docs) if (!out[d.doc_type] || out[d.doc_type]!.version < d.version) out[d.doc_type] = d;
  return out;
}

const TAB_LABEL: Record<DocType, string> = {
  EK1: "EK-1", EK2: "EK-2", EXCEL: "Excel", ONAY_BELGESI: "Onay belgesi", DEFTER: "Defter", SICIL_FISI: "Sicil fişi",
};

function DocViewer({ app }: { app: ApplicationDetail }) {
  const latest = latestByType(app.documents);
  const types = (["EK1", "EK2", "EXCEL", "ONAY_BELGESI", "DEFTER", "SICIL_FISI"] as DocType[]).filter((t) => latest[t]);
  const [type, setType] = useState<DocType | null>(latest.DEFTER ? "DEFTER" : types[0] ?? null);
  const doc = type ? latest[type] : undefined;
  const [url, setUrl] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const isPdf = doc && doc.doc_type !== "EXCEL";

  useEffect(() => {
    if (!doc || !isPdf) return;
    let alive = true;
    let made: string | null = null;
    api.documentUrl(app.id, doc.id)
      .then((u) => { made = u; if (alive) setUrl(u); else URL.revokeObjectURL(u); })
      .catch((e) => alive && setErr(e.message));
    return () => { alive = false; if (made) URL.revokeObjectURL(made); setUrl(null); };
  }, [app.id, doc, isPdf]);

  if (!doc) {
    return <div className="rounded-lg border border-dashed border-slate-300 p-10 text-center text-sm text-slate-500">Belge yüklenmemiş.</div>;
  }
  return (
    <section aria-label="Belge" className="flex min-h-[70vh] flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm lg:sticky lg:top-4 lg:h-[calc(100vh-2rem)]">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-3 py-2">
        <div role="tablist" className="flex gap-1 text-sm">
          {types.map((t) => (
            <button key={t} role="tab" aria-selected={type === t} onClick={() => setType(t)}
                    className={`rounded px-2.5 py-1 ${type === t ? "bg-brand-700 text-white" : "text-slate-600 hover:bg-slate-100"}`}>
              {TAB_LABEL[t]}
            </button>
          ))}
        </div>
        <span className="text-xs text-slate-500">sürüm {doc.version} · {trDate(doc.uploaded_at)}</span>
      </div>
      {err && <div className="p-3"><ErrorNote message={err} /></div>}
      {isPdf ? (
        url ? <iframe title={DOC[doc.doc_type].label} src={url} className="w-full flex-1" />
            : <p className="p-6 text-sm text-slate-500">Belge açılıyor…</p>
      ) : (
        <div className="p-6 text-sm text-slate-600">
          Excel önizlenemiyor.{" "}
          <button className="underline" onClick={() => api.openDocument(app.id, doc.id).catch((e) => setErr(e.message))}>İndir</button>
        </div>
      )}
    </section>
  );
}

function DefterPanel({ app, onDone, onReload, onError }: {
  app: ApplicationDetail; onDone: (a: ApplicationDetail) => void; onReload: () => void; onError: (m: string) => void;
}) {
  const d = app.defter;
  const sicil = latestByType(app.documents).SICIL_FISI;
  const [picked, setPicked] = useState<Set<number>>(new Set());
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const reviewing = app.status === "DEFTER_YUKLENDI";
  const accepted = app.status === "DEFTER_KABUL_EDILDI";
  const done = app.status === "TAMAMLANDI";

  async function run(fn: () => Promise<unknown>) {
    setBusy(true);
    try {
      const r = await fn();
      if (r && typeof r === "object" && "status" in r) onDone(r as ApplicationDetail);
      else onReload();
      setPicked(new Set());
      setNote("");
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function uploadSicil(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (f) await run(() => api.uploadSicilFisi(app.id, f));
  }

  function toggle(n: number) {
    setPicked((s) => {
      const x = new Set(s);
      if (x.has(n)) x.delete(n);
      else x.add(n);
      return x;
    });
  }

  const ozet = d?.ozet;
  const notes = new Map((ozet?.sayfalar ?? []).map((p) => [p.sayfa, p]));
  const flagged = (ozet?.sayfalar ?? []).filter((p) => p.dikkat);

  return (
    <section aria-labelledby="defter" className="space-y-3 rounded-xl border border-slate-200 bg-white shadow-sm p-4">
      <div className="flex items-center justify-between gap-2">
        <h2 id="defter" className="font-semibold">Staj defteri</h2>
        {d && <span className="text-xs text-slate-500">sürüm {d.version} · {d.sayfa_sayisi} sayfa</span>}
      </div>

      {!d ? (
        <p className="text-sm text-slate-600">Öğrenci henüz defter yüklemedi.</p>
      ) : (
        <>
          {d.acik_talep && (
            <p className="rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900">
              Öğrenciden {d.acik_talep.sayfalar.join(", ")}. sayfalar bekleniyor — &quot;{d.acik_talep.aciklama}&quot;
            </p>
          )}
          <div className="text-sm">
            <div className="flex items-center justify-between gap-2">
              <p className="font-medium">YZ özeti</p>
              {!done && (
                <button className={btnGhost} disabled={busy} onClick={() => run(() => api.rerunDefterSummary(app.id))}>
                  {busy ? "Çalışıyor…" : ozet ? "Özeti yenile" : "Özeti çıkar"}
                </button>
              )}
            </div>
            {!ozet ? (
              <p className="mt-1 text-slate-500">Özet hazırlanıyor… Birkaç saniye sonra sayfayı yenileyin.</p>
            ) : ozet.error ? (
              <p className="mt-1 text-rose-700">Özet çıkarılamadı: {ozet.error}</p>
            ) : (
              <>
                <p className="mt-1 text-slate-700">{ozet.genel_ozet}</p>
                <p className="mt-1 text-xs text-slate-500">
                  {ozet.source} · {trDate(ozet.created_at)} · {flagged.length ? `${flagged.length} sayfada dikkat notu` : "dikkat notu yok"}
                </p>
              </>
            )}
          </div>

          <fieldset disabled={!reviewing || busy} className="min-w-0">
            <legend className="text-sm font-medium">Sayfalar{reviewing && " — reddedilecekleri işaretleyin"}</legend>
            <ul className="mt-2 max-h-80 divide-y divide-slate-100 overflow-y-auto rounded-md border border-slate-200 text-sm">
              {Array.from({ length: d.sayfa_sayisi }, (_, i) => i + 1).map((n) => {
                const p = notes.get(n);
                return (
                  <li key={n} className={`flex gap-2 px-3 py-2 ${p?.dikkat ? "bg-amber-50" : ""}`}>
                    <input type="checkbox" id={`sayfa-${n}`} className="mt-1" checked={picked.has(n)} onChange={() => toggle(n)}
                           aria-label={`${n}. sayfayı reddet`} />
                    <label htmlFor={`sayfa-${n}`} className="min-w-0 flex-1">
                      <span className="font-medium tabular-nums">{n}. sayfa</span>
                      {p?.dikkat && <span className="ml-2 font-medium text-amber-800">⚠ {p.dikkat}</span>}
                      {p?.ozet && <span className="block truncate text-slate-500">{p.ozet}</span>}
                    </label>
                  </li>
                );
              })}
            </ul>
          </fieldset>

          {reviewing && (
            <div className="space-y-2">
              <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2} maxLength={1000} className={input}
                        aria-label="Sayfa reddi notu" placeholder="Öğrenciye not — sayfaları neden kabul etmediğiniz (zorunlu)" />
              <button className={btnGhost} disabled={busy || picked.size === 0 || !note.trim()}
                      onClick={() => run(() => api.requestDefterRevision(app.id, [...picked].sort((a, b) => a - b), note.trim()))}>
                Seçili sayfaları reddet ({picked.size})
              </button>
            </div>
          )}
        </>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-sm">
        <span>
          Sicil fişi:{" "}
          {sicil ? <span className="text-emerald-700">arşivde (sürüm {sicil.version})</span> : <span className="text-amber-700">eklenmedi</span>}
        </span>
        {!done && (
          <label className={`${btnGhost} cursor-pointer ${busy ? "pointer-events-none opacity-50" : ""}`}>
            {sicil ? "Yeni tarama yükle" : "Sicil fişi yükle (PDF)"}
            <input type="file" accept={DOC.SICIL_FISI.accept} className="sr-only" onChange={uploadSicil} aria-label="Sicil fişi yükle" />
          </label>
        )}
      </div>

      {reviewing && (
        <div className="border-t border-slate-100 pt-3">
          <button className={btn} disabled={busy || !d || picked.size > 0}
                  onClick={() => confirm("Defter kabul edilecek; öğrenci artık defteri değiştiremez. Onaylıyor musunuz?")
                    && run(() => api.acceptDefter(app.id))}>
            Defteri kabul et
          </button>
          <p className="mt-1 text-xs text-slate-500">Final onay, defter kabul edildikten sonra açılır.</p>
        </div>
      )}
      {accepted && (
        <div className="border-t border-slate-100 pt-3">
          <p className="mb-2 text-sm text-emerald-800">Defter kabul edildi.</p>
          <button className={btn} disabled={busy || !sicil}
                  onClick={() => confirm("Staj tamamlanacak ve öğrenci danışman listesine aktarılacak. Onaylıyor musunuz?")
                    && run(() => api.complete(app.id))}>
            Final onay ve aktar
          </button>
          {!sicil && <p className="mt-1 text-xs text-slate-500">Aktarım için önce sicil fişini ekleyin.</p>}
        </div>
      )}
      {done && <p className="text-sm text-emerald-800">Staj tamamlandı; öğrenci danışman listesinde.</p>}
    </section>
  );
}

function DecisionPanel({ app, onDone, onError }: {
  app: ApplicationDetail; onDone: (a: ApplicationDetail) => void; onError: (m: string) => void;
}) {
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const canDecide = REVIEWABLE.has(app.status);
  const canRevoke = app.status === "ONAYLANDI";
  const approvalStage = app.status === "BUROYA_GONDERILDI" || app.status === "OKUL_ONAYI_VERILDI";

  async function run(fn: () => Promise<ApplicationDetail>) {
    setBusy(true);
    try {
      onDone(await fn());
      setNote("");
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function uploadApproval(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (f) await run(() => api.uploadApproval(app.id, f));
  }

  if (approvalStage) {
    return (
      <section className="rounded-lg border border-violet-200 bg-violet-50 p-4">
        <h2 className="font-semibold text-violet-950">Okul onay belgesi</h2>
        <p className="mt-1 text-sm text-violet-900">
          {app.status === "OKUL_ONAYI_VERILDI"
            ? "Belge öğrenciye iletildi. Gerekirse yeni sürüm yükleyebilirsiniz."
            : "Staj bürosunun imzaladığı onay belgesini yükleyin; öğrenci kendi ekranında görür."}
        </p>
        <label className={`${btn} mt-3 cursor-pointer ${busy ? "pointer-events-none opacity-50" : ""}`}>
          {busy ? "Yükleniyor…" : "Onay belgesi yükle (PDF)"}
          <input type="file" accept=".pdf,application/pdf" className="sr-only" onChange={uploadApproval}
                 aria-label="Onay belgesi yükle" />
        </label>
      </section>
    );
  }
  if (app.status === "DEFTER_YUKLENDI" || app.status === "DEFTER_DUZELTME_ISTENDI" || app.status === "DEFTER_KABUL_EDILDI"
      || app.status === "TAMAMLANDI") return null;
  if (!canDecide && !canRevoke) {
    return (
      <p className="rounded-xl border border-slate-200 bg-white shadow-sm p-4 text-sm text-slate-600">
        {app.status === "TASLAK" ? "Öğrenci henüz EK-1 yüklemedi." : `Durum: ${STATUS[app.status].label}.`}
      </p>
    );
  }
  return (
    <section className="rounded-xl border border-slate-200 bg-white shadow-sm p-4">
      <h2 className="font-semibold">Komisyon kararı</h2>
      {app.eksik_belgeler.length > 0 && (
        <p className="mt-1 text-sm text-amber-800">Eksik belge: {app.eksik_belgeler.map((t) => DOC[t].label).join(", ")}</p>
      )}
      <textarea value={note} onChange={(e) => setNote(e.target.value)} rows={3} maxLength={1000}
                className={`${input} mt-3`} aria-label="Öğrenciye not"
                placeholder={canRevoke ? "Onayı geri alma gerekçesi (öğrenci görür)" : "Öğrenciye not — düzeltme isteğinde zorunlu"} />
      <div className="mt-3 flex flex-wrap gap-2">
        {canDecide && (
          <button className={btn} disabled={busy || app.eksik_belgeler.length > 0}
                  onClick={() => run(() => api.decide(app.id, "onay", note))}>
            Onayla
          </button>
        )}
        <button className={btnGhost} disabled={busy || !note.trim()}
                onClick={() => run(() => api.decide(app.id, "duzeltme", note))}>
          {canRevoke ? "Onayı geri al, düzeltme iste" : "Düzeltme iste"}
        </button>
      </div>
    </section>
  );
}

function AuditPanel({ app, onRerun, onError }: { app: ApplicationDetail; onRerun: () => void; onError: (m: string) => void }) {
  const [busy, setBusy] = useState(false);
  const run = app.son_denetim;
  const objections = new Map(app.itirazlar.filter((o) => o.run_id === run?.id).map((o) => [o.rule_no, o]));

  async function rerun() {
    setBusy(true);
    try {
      await api.rerunAi(app.id);
      onRerun();
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const groups: { key: RuleResult["verdict"]; title: string; tone: string }[] = [
    { key: "yanlış", title: "Hatalı", tone: "border-rose-200 bg-rose-50 text-rose-900" },
    { key: "belirsiz", title: "Bakmanız gereken", tone: "border-amber-200 bg-amber-50 text-amber-900" },
  ];

  return (
    <section aria-labelledby="denetim" className="space-y-3">
      <div className="flex items-center justify-between gap-2">
        <h2 id="denetim" className="font-semibold">Ön denetim</h2>
        {REVIEWABLE.has(app.status) && app.documents.some((d) => d.doc_type === "EK1") && (
          <button className={btnGhost} onClick={rerun} disabled={busy}>{busy ? "Çalışıyor…" : "YZ denetimini yeniden çalıştır"}</button>
        )}
      </div>
      {!run ? (
        <p className="text-sm text-slate-500">Henüz denetim sonucu yok.</p>
      ) : (
        <>
          <p className="text-xs text-slate-500">
            {run.source === "yz" ? "YZ" : "Manuel"} denetimi · {trDate(run.created_at)} · belge #{run.document_id}
          </p>
          {groups.map((g) => {
            const rs = run.results.filter((r) => r.verdict === g.key);
            if (!rs.length) return null;
            return (
              <div key={g.key} className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
                <p className={`border-b px-3 py-1.5 text-sm font-medium ${g.tone}`}>{g.title} ({rs.length})</p>
                <ul className="divide-y divide-slate-100">
                  {rs.map((r) => {
                    const o = objections.get(r.rule_no);
                    return (
                      <li key={r.rule_no} className="px-3 py-2 text-sm">
                        <p className="font-medium"><span className="mr-1.5 tabular-nums text-slate-400">{r.rule_no}.</span>{r.title}</p>
                        {r.reason && <p className="text-slate-600">{r.reason}</p>}
                        {o && (
                          <p className="mt-1 rounded bg-sky-50 px-2 py-1 text-xs text-sky-900">
                            Öğrenci itirazı: imza/kaşe ıslak{o.aciklama ? ` — "${o.aciklama}"` : ""}
                          </p>
                        )}
                      </li>
                    );
                  })}
                </ul>
              </div>
            );
          })}
          <details className="rounded-xl border border-slate-200 bg-white shadow-sm">
            <summary className="cursor-pointer px-3 py-1.5 text-sm text-slate-700">Tüm maddeler ({run.results.length})</summary>
            <ul className="divide-y divide-slate-100 text-sm">
              {run.results.map((r) => (
                <li key={r.rule_no} className="flex gap-2 px-3 py-1.5">
                  <span className="w-6 shrink-0 tabular-nums text-slate-400">{r.rule_no}</span>
                  <span className="flex-1">{r.title}</span>
                  <span className={`shrink-0 font-medium ${VERDICT[r.verdict].tone}`}>{VERDICT[r.verdict].label}</span>
                </li>
              ))}
            </ul>
          </details>
        </>
      )}
    </section>
  );
}

function History({ app }: { app: ApplicationDetail }) {
  return (
    <section aria-labelledby="gecmis">
      <h2 id="gecmis" className="font-semibold">Süreç geçmişi</h2>
      <ol className="mt-2 space-y-2 text-sm">
        {[...app.history].reverse().map((h, i) => (
          <li key={i} className="border-l-2 border-slate-200 pl-3">
            <span className="font-medium">{STATUS[h.new_status].label}</span>
            <span className="ml-2 text-xs text-slate-500">{trDate(h.created_at)}</span>
            {h.note && <p className="text-slate-600">{h.note}</p>}
          </li>
        ))}
      </ol>
    </section>
  );
}
