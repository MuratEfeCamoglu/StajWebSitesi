"use client";

import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { BackLink, Yukleniyor, ErrorNote, btn, btnGhost } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { StatusBadge } from "@/components/StatusBadge";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { api, type ApplicationDetail, type DocType, type DocumentInfo, type RuleResult } from "@/lib/api";
import { demoBasvuru } from "@/lib/demo";
import { DEFTER_STAGE, DOC, REVIEWABLE, STATUS, VERDICT, trDate, trDay } from "@/lib/labels";

export default function KomisyonDetay() {
  const { id } = useParams<{ id: string }>();
  const appId = Number(id);
  const [app, setApp] = useState<ApplicationDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => api.get(appId).then(setApp).catch((e) => setError(e.message)), [appId]);
  useEffect(() => { load(); }, [load]);

  if (error && !app) return <ErrorNote message={error} />;
  if (!app) return <Yukleniyor />;

  const update = (a: ApplicationDetail) => { setError(null); setApp(a); };

  return (
    <div className="space-y-8">
      <div>
        <BackLink href="/komisyon/basvurular">Başvurular</BackLink>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="baslik">{app.ogrenci.ad_soyad}</h1>
            <p className="mt-1 flex flex-wrap gap-x-5 gap-y-0.5 text-muted-foreground">
              <span className="tabular-nums">{app.ogrenci.ogrenci_no}</span>
              <span className="break-all">{app.ogrenci.email}</span>
              <span>{app.donem} {app.ucretli ? "ücretli" : "ücretsiz"}</span>
              {app.firma_adi && <span className="font-medium text-foreground">{app.firma_adi}</span>}
              {app.baslama_tarihi && app.bitis_tarihi && <span>{trDay(app.baslama_tarihi)} – {trDay(app.bitis_tarihi)}</span>}
            </p>
          </div>
          <StatusBadge status={app.status} />
        </div>
      </div>
      <ErrorNote message={error} />

      <div className="grid grid-cols-1 gap-x-[clamp(2rem,4vw,5rem)] gap-y-12 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
        <DocViewer app={app} />
        <div className="space-y-12">
          {(DEFTER_STAGE.has(app.status) || app.status === "DEFTER_KABUL_EDILDI" || app.status === "TAMAMLANDI") && (
            <DefterPanel app={app} onDone={update} onReload={load} onError={setError} />
          )}
          {/* Karar beklerken önce kontrol, sonra karar. */}
          {REVIEWABLE.has(app.status) && <AuditPanel app={app} onRerun={load} onError={setError} />}
          <DecisionPanel app={app} onDone={update} onError={setError} />
          {!REVIEWABLE.has(app.status) && <AuditPanel app={app} onRerun={load} onError={setError} />}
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
  // Bir kez indirilen belge ekran açık kaldıkça saklanır: sekme değişince ya da başvuru yenilenince baştan inmez.
  const [urls, setUrls] = useState<Record<number, string>>({});
  const made = useRef<string[]>([]);
  const [err, setErr] = useState<string | null>(null);
  const isPdf = doc && doc.doc_type !== "EXCEL";
  const pdfId = isPdf ? doc.id : null;
  const url = pdfId === null ? undefined : urls[pdfId];

  useEffect(() => {
    if (pdfId === null || url) return;
    let alive = true;
    api.documentUrl(app.id, pdfId)
      .then((u) => {
        if (!alive) return URL.revokeObjectURL(u);
        made.current.push(u);
        setErr(null);
        setUrls((x) => ({ ...x, [pdfId]: u }));
      })
      .catch((e) => alive && setErr(e.message));
    return () => { alive = false; };
  }, [app.id, pdfId, url]);
  useEffect(() => () => { made.current.forEach((u) => URL.revokeObjectURL(u)); made.current = []; }, []);

  if (!doc) {
    return <div className="text-muted-foreground">Belge yüklenmemiş.</div>;
  }
  return (
    <section aria-label="Belge" className="flex min-h-[60dvh] flex-col sm:min-h-[70vh] lg:sticky lg:top-20 lg:h-[calc(100vh-6rem)]">
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 pb-3">
        <Tabs value={type ?? ""} onValueChange={(t) => setType(t as DocType)}>
          <TabsList className="max-w-full flex-wrap group-data-horizontal/tabs:h-auto">
            {types.map((t) => <TabsTrigger key={t} value={t} aria-controls={undefined} className="px-3 py-1.5">{TAB_LABEL[t]}</TabsTrigger>)}
          </TabsList>
        </Tabs>
        <span className="flex flex-wrap items-center gap-x-3 text-sm text-muted-foreground">
          sürüm {doc.version}, {trDate(doc.uploaded_at)}
          {isPdf && url && <a href={url} target="_blank" rel="noreferrer" className="font-medium text-primary underline-offset-4 hover:underline">Yeni sekmede aç</a>}
        </span>
      </div>
      {err && <div className="pb-3"><ErrorNote message={err} /></div>}
      {isPdf ? (
        url ? <iframe title={DOC[doc.doc_type].label} src={url} className="w-full flex-1 rounded-lg bg-muted" />
            : <p className="py-6 text-muted-foreground">Belge açılıyor…</p>
      ) : (
        <div className="py-6 text-muted-foreground">
          Excel önizlenemiyor.{" "}
          <button className="underline" onClick={() => api.downloadDocument(app.id, doc.id, doc.original_name).catch((e) => setErr(e.message))}>İndir</button>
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
  const [ozetleniyor, setOzetleniyor] = useState(false);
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

  // Özet kararı bekletmez: kendi durumu var, çıkarken defter onaylanabilir ya da sayfa reddedilebilir.
  async function ozetle() {
    setOzetleniyor(true);
    try {
      await api.rerunDefterSummary(app.id);
      onReload();
    } catch (e) {
      onError((e as Error).message);
    } finally {
      setOzetleniyor(false);
    }
  }

  const ozetBekleniyor = !!d && !d.ozet;
  useEffect(() => {
    if (!ozetBekleniyor) return;
    let kalan = 36;  // 3 dakika; sonra "Özeti çıkar" düğmesi yeter
    const t = setInterval(() => { if (kalan-- > 0) onReload(); else clearInterval(t); }, 5000);
    return () => clearInterval(t);
  }, [ozetBekleniyor, onReload]);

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
    <section aria-labelledby="defter" className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <h2 id="defter" className="ara-baslik">Staj defteri</h2>
        {d && <span className="text-xs text-muted-foreground">sürüm {d.version}, {d.sayfa_sayisi} sayfa</span>}
      </div>

      {!d ? (
        <p className="text-sm text-muted-foreground">Öğrenci henüz defter yüklemedi.</p>
      ) : (
        <>
          {d.acik_talep && (
            <p className="rounded-lg bg-amber-50 px-4 py-3 text-sm text-amber-900">
              Öğrenciden {d.acik_talep.sayfalar.join(", ")}. sayfalar bekleniyor: &quot;{d.acik_talep.aciklama}&quot;
            </p>
          )}
          {reviewing && (
            <div>
              <Button disabled={busy || picked.size > 0}
                      onClick={() => confirm("Defter kabul edilecek; öğrenci artık defteri değiştiremez. Onaylıyor musunuz?")
                        && run(() => api.acceptDefter(app.id))}>
                Defteri elle onayla
              </Button>
              <p className="mt-1 text-xs text-muted-foreground">
                {picked.size > 0 ? "Onaylamak için sayfa işaretlerini kaldırın." : "Defteri kendiniz inceleyip onaylayabilirsiniz; YZ özetini beklemeniz gerekmez."}
              </p>
            </div>
          )}
          <div className="text-sm">
            <div className="flex items-center justify-between gap-2">
              <p className="font-medium">YZ özeti</p>
              {!done && (
                <Button variant="outline" disabled={busy || ozetleniyor} onClick={ozetle}>
                  {ozetleniyor ? "Çalışıyor…" : ozet ? "Özeti yenile" : "Özeti çıkar"}
                </Button>
              )}
            </div>
            {!ozet ? (
              <p className="mt-1 text-muted-foreground">Özet arka planda hazırlanıyor; bitince burada görünür.</p>
            ) : ozet.error ? (
              <p className="mt-1 text-rose-700">Özet çıkarılamadı: {ozet.error}</p>
            ) : (
              <>
                <p className="mt-1 text-foreground">{ozet.genel_ozet}</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  Kaynak: {ozet.source}, {trDate(ozet.created_at)}, {flagged.length ? `${flagged.length} sayfada dikkat notu` : "dikkat notu yok"}
                </p>
              </>
            )}
          </div>

          <fieldset disabled={!reviewing || busy} className="min-w-0">
            <legend className="text-sm font-medium">Sayfalar{reviewing && " (reddedilecekleri işaretleyin)"}</legend>
            <ul className="mt-2 max-h-96 divide-y overflow-y-auto border-y text-sm">
              {Array.from({ length: d.sayfa_sayisi }, (_, i) => i + 1).map((n) => {
                const p = notes.get(n);
                return (
                  <li key={n} className={`flex gap-2 px-3 py-2 ${p?.dikkat ? "bg-amber-50" : ""}`}>
                    <input type="checkbox" id={`sayfa-${n}`} className="mt-1" checked={picked.has(n)} onChange={() => toggle(n)}
                           aria-label={`${n}. sayfayı reddet`} />
                    <label htmlFor={`sayfa-${n}`} className="min-w-0 flex-1">
                      <span className="font-medium tabular-nums">{n}. sayfa</span>
                      {p?.dikkat && <span className="ml-2 font-medium text-amber-800">{p.dikkat}</span>}
                      {p?.ozet && <span className="block truncate text-muted-foreground">{p.ozet}</span>}
                    </label>
                  </li>
                );
              })}
            </ul>
          </fieldset>

          {reviewing && (
            <div className="space-y-2">
              <Textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2} maxLength={1000}
                        aria-label="Sayfa reddi notu" placeholder="Sayfaları neden kabul etmediğiniz (öğrenci görür, zorunlu)" />
              <Button variant="outline" disabled={busy || picked.size === 0 || !note.trim()}
                      onClick={() => run(() => api.requestDefterRevision(app.id, [...picked].sort((a, b) => a - b), note.trim()))}>
                Seçili sayfaları reddet ({picked.size})
              </Button>
            </div>
          )}
        </>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2">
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
      {!done && !sicil && demoBasvuru(app.ogrenci.email) && (
        <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 rounded-lg bg-secondary px-5 py-4">
          <p className="min-w-0 flex-1 basis-48 text-sm">Demo öğrenci: dosya seçmeden, sahte verilerle hazır fişi kullanabilirsiniz.</p>
          <Button variant="outline" disabled={busy} onClick={() => run(() => api.demoSicilFisi(app.id))}>Hazır sicil fişini ekle</Button>
        </div>
      )}

      {accepted && (
        <div>
          <p className="mb-2 text-sm text-emerald-800">Defter kabul edildi.</p>
          <Button disabled={busy || !sicil}
                  onClick={() => confirm("Staj tamamlanacak ve öğrenci danışman listesine aktarılacak. Onaylıyor musunuz?")
                    && run(() => api.complete(app.id))}>
            Final onay ve aktar
          </Button>
          {!sicil && <p className="mt-1 text-xs text-muted-foreground">Aktarım için önce sicil fişini ekleyin.</p>}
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
  const hatali = app.son_denetim?.results.filter((r) => r.verdict === "yanlış") ?? [];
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
      <section>
        <h2 className="ara-baslik">Okul onay belgesi</h2>
        <p className="mt-1 text-sm">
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
      <p className="text-muted-foreground">
        {app.status === "TASLAK" ? "Öğrenci henüz EK-1 yüklemedi." : `Durum: ${STATUS[app.status].label}.`}
      </p>
    );
  }
  return (
    <section>
      <h2 className="ara-baslik">Komisyon kararı</h2>
      {app.eksik_belgeler.length > 0 && (
        <p className="mt-1 text-sm text-amber-800">Eksik belge: {app.eksik_belgeler.map((t) => DOC[t].label).join(", ")}</p>
      )}
      {canDecide && !app.son_denetim && (
        <p className="mt-1 text-sm text-amber-800">EK-1 henüz denetlenmedi. Denetlemeden onaylarsanız büroya giden Excel&apos;de TC kimlik no boş kalır.</p>
      )}
      {canDecide && hatali.length > 0 && (
        <Button variant="outline" className="mt-3" onClick={() => setNote(hatali.map((r) => r.reason || r.title).join("\n").slice(0, 1000))}>
          Hatalı maddeleri nota yaz
        </Button>
      )}
      <Textarea value={note} onChange={(e) => setNote(e.target.value)} rows={3} maxLength={1000}
                className="mt-3" aria-label="Öğrenciye not"
                placeholder={canRevoke ? "Onayı geri alma gerekçesi (öğrenci görür)" : "Öğrenciye not (düzeltme isteğinde zorunlu)"} />
      <div className="mt-3 flex flex-wrap gap-2">
        {canDecide && (
          <Button disabled={busy || app.eksik_belgeler.length > 0}
                  onClick={() => run(() => api.decide(app.id, "onay", note))}>
            Onayla
          </Button>
        )}
        <Button variant="outline" disabled={busy || !note.trim()}
                onClick={() => run(() => api.decide(app.id, "duzeltme", note))}>
          {canRevoke ? "Onayı geri al, düzeltme iste" : "Düzeltme iste"}
        </Button>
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
    { key: "yanlış", title: "Hatalı", tone: "text-rose-700" },
    { key: "belirsiz", title: "Bakmanız gereken", tone: "text-amber-800" },
  ];

  return (
    <section aria-labelledby="denetim" className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <h2 id="denetim" className="ara-baslik">Belge denetimi</h2>
        {REVIEWABLE.has(app.status) && app.documents.some((d) => d.doc_type === "EK1") && (
          <Button variant={run ? "outline" : "default"} onClick={rerun} disabled={busy}>{busy ? "Denetleniyor…" : run ? "Yeniden denetle" : "EK-1'i denetle"}</Button>
        )}
      </div>
      {!run ? (
        <p className="text-sm text-muted-foreground">Bu EK-1 sürümü henüz denetlenmedi. Sonucu yalnız komisyon görür.</p>
      ) : (
        <>
          <p className="text-xs text-muted-foreground">
            {run.source === "yz" ? "YZ" : "Manuel"} denetimi, {trDate(run.created_at)}, belge #{run.document_id}
          </p>
          {groups.map((g) => {
            const rs = run.results.filter((r) => r.verdict === g.key);
            if (!rs.length) return null;
            return (
              <div key={g.key}>
                <p className={`font-semibold ${g.tone}`}>{g.title} ({rs.length})</p>
                <ul className="divide-y divide-border">
                  {rs.map((r) => {
                    const o = objections.get(r.rule_no);
                    return (
                      <li key={r.rule_no} className="py-3">
                        <p className="font-medium"><span className="mr-1.5 tabular-nums text-muted-foreground">{r.rule_no}.</span>{r.title}</p>
                        {r.reason && <p className="text-muted-foreground">{r.reason}</p>}
                        {o && (
                          <p className="mt-1 text-sm font-medium text-sky-800">
                            Öğrenci itirazı: imza/kaşe ıslak{o.aciklama ? `. "${o.aciklama}"` : ""}
                          </p>
                        )}
                      </li>
                    );
                  })}
                </ul>
              </div>
            );
          })}
          <details>
            <summary className="cursor-pointer py-2 font-medium text-primary">Tüm maddeler ({run.results.length})</summary>
            <ul className="divide-y divide-border text-sm">
              {run.results.map((r) => (
                <li key={r.rule_no} className="flex gap-2 py-2">
                  <span className="w-6 shrink-0 tabular-nums text-muted-foreground">{r.rule_no}</span>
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
      <h2 id="gecmis" className="ara-baslik">Süreç geçmişi</h2>
      <ol className="mt-4 space-y-4 border-l-2 border-secondary pl-5">
        {[...app.history].reverse().map((h, i) => (
          <li key={i}>
            <span className="font-medium">{STATUS[h.new_status].label}</span>
            <span className="ml-2 text-sm text-muted-foreground">{trDate(h.created_at)}</span>
            {h.note && <p className="text-muted-foreground">{h.note}</p>}
          </li>
        ))}
      </ol>
    </section>
  );
}
