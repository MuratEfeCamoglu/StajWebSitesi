"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { ErrorNote, btn, btnGhost, input } from "@/components/Shell";
import { StatusBadge } from "@/components/StatusBadge";
import { api, type ApplicationDetail, type DocType, type DocumentInfo, type RuleResult } from "@/lib/api";
import { DOC, REVIEWABLE, STATUS, VERDICT, trDate } from "@/lib/labels";

export default function KomisyonDetay() {
  const { id } = useParams<{ id: string }>();
  const appId = Number(id);
  const [app, setApp] = useState<ApplicationDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => api.get(appId).then(setApp).catch((e) => setError(e.message)), [appId]);
  useEffect(() => { load(); }, [load]);

  if (error && !app) return <ErrorNote message={error} />;
  if (!app) return <p className="text-sm text-stone-500">Yükleniyor…</p>;

  const update = (a: ApplicationDetail) => { setError(null); setApp(a); };

  return (
    <div className="space-y-5">
      <div>
        <Link href="/komisyon" className="text-sm text-stone-500 hover:text-stone-900">← Başvurular</Link>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-xl font-semibold tracking-tight">{app.ogrenci.ad_soyad}</h1>
            <p className="text-sm text-stone-500">
              <span className="tabular-nums">{app.ogrenci.ogrenci_no}</span> · {app.ogrenci.email} · {app.donem} ·{" "}
              {app.ucretli ? "ücretli" : "ücretsiz"}
            </p>
          </div>
          <StatusBadge status={app.status} />
        </div>
      </div>
      <ErrorNote message={error} />

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
        <DocViewer app={app} />
        <div className="space-y-5">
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

function DocViewer({ app }: { app: ApplicationDetail }) {
  const latest = latestByType(app.documents);
  const types = (["EK1", "EK2", "EXCEL", "ONAY_BELGESI"] as DocType[]).filter((t) => latest[t]);
  const [type, setType] = useState<DocType | null>(types[0] ?? null);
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
    return <div className="rounded-lg border border-dashed border-stone-300 p-10 text-center text-sm text-stone-500">Belge yüklenmemiş.</div>;
  }
  return (
    <section aria-label="Belge" className="flex min-h-[70vh] flex-col overflow-hidden rounded-lg border border-stone-200 bg-white lg:sticky lg:top-4 lg:h-[calc(100vh-2rem)]">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stone-200 px-3 py-2">
        <div role="tablist" className="flex gap-1 text-sm">
          {types.map((t) => (
            <button key={t} role="tab" aria-selected={type === t} onClick={() => setType(t)}
                    className={`rounded px-2.5 py-1 ${type === t ? "bg-stone-900 text-white" : "text-stone-600 hover:bg-stone-100"}`}>
              {t === "EK1" ? "EK-1" : t === "EK2" ? "EK-2" : t === "EXCEL" ? "Excel" : "Onay belgesi"}
            </button>
          ))}
        </div>
        <span className="text-xs text-stone-500">sürüm {doc.version} · {trDate(doc.uploaded_at)}</span>
      </div>
      {err && <div className="p-3"><ErrorNote message={err} /></div>}
      {isPdf ? (
        url ? <iframe title={DOC[doc.doc_type].label} src={url} className="w-full flex-1" />
            : <p className="p-6 text-sm text-stone-500">Belge açılıyor…</p>
      ) : (
        <div className="p-6 text-sm text-stone-600">
          Excel önizlenemiyor.{" "}
          <button className="underline" onClick={() => api.openDocument(app.id, doc.id).catch((e) => setErr(e.message))}>İndir</button>
        </div>
      )}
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
  if (!canDecide && !canRevoke) {
    return (
      <p className="rounded-lg border border-stone-200 bg-white p-4 text-sm text-stone-600">
        {app.status === "TASLAK" ? "Öğrenci henüz EK-1 yüklemedi." : `Durum: ${STATUS[app.status].label}.`}
      </p>
    );
  }
  return (
    <section className="rounded-lg border border-stone-200 bg-white p-4">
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
        <p className="text-sm text-stone-500">Henüz denetim sonucu yok.</p>
      ) : (
        <>
          <p className="text-xs text-stone-500">
            {run.source === "yz" ? "YZ" : "Manuel"} denetimi · {trDate(run.created_at)} · belge #{run.document_id}
          </p>
          {groups.map((g) => {
            const rs = run.results.filter((r) => r.verdict === g.key);
            if (!rs.length) return null;
            return (
              <div key={g.key} className="overflow-hidden rounded-lg border border-stone-200 bg-white">
                <p className={`border-b px-3 py-1.5 text-sm font-medium ${g.tone}`}>{g.title} ({rs.length})</p>
                <ul className="divide-y divide-stone-100">
                  {rs.map((r) => {
                    const o = objections.get(r.rule_no);
                    return (
                      <li key={r.rule_no} className="px-3 py-2 text-sm">
                        <p className="font-medium"><span className="mr-1.5 tabular-nums text-stone-400">{r.rule_no}.</span>{r.title}</p>
                        {r.reason && <p className="text-stone-600">{r.reason}</p>}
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
          <details className="rounded-lg border border-stone-200 bg-white">
            <summary className="cursor-pointer px-3 py-1.5 text-sm text-stone-700">Tüm maddeler ({run.results.length})</summary>
            <ul className="divide-y divide-stone-100 text-sm">
              {run.results.map((r) => (
                <li key={r.rule_no} className="flex gap-2 px-3 py-1.5">
                  <span className="w-6 shrink-0 tabular-nums text-stone-400">{r.rule_no}</span>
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
          <li key={i} className="border-l-2 border-stone-200 pl-3">
            <span className="font-medium">{STATUS[h.new_status].label}</span>
            <span className="ml-2 text-xs text-stone-500">{trDate(h.created_at)}</span>
            {h.note && <p className="text-stone-600">{h.note}</p>}
          </li>
        ))}
      </ol>
    </section>
  );
}
