"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { BackLink, Yukleniyor, ErrorNote, btn, btnGhost } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { StatusBadge } from "@/components/StatusBadge";
import { api, type ApplicationDetail, type DocType, type RuleResult } from "@/lib/api";
import { DEFTER_STAGE, DOC, OBJECTABLE, STATUS, STUDENT_EDITABLE, VERDICT, trDate, trDay } from "@/lib/labels";

const POLL_MS = 3000;
const POLL_MAX = 40;

export default function BasvuruDetay() {
  const { id } = useParams<{ id: string }>();
  const appId = Number(id);
  const [app, setApp] = useState<ApplicationDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tries, setTries] = useState(0);

  const load = useCallback(() => api.get(appId).then(setApp).catch((e) => setError(e.message)), [appId]);
  useEffect(() => { load(); }, [load]);

  const waiting = (app ? awaitingAudit(app) : false) && tries < POLL_MAX;
  useEffect(() => {
    if (!waiting) return;
    const t = setTimeout(() => { setTries((n) => n + 1); load(); }, POLL_MS);
    return () => clearTimeout(t);
  }, [waiting, app, load]);

  if (error && !app) return <ErrorNote message={error} />;
  if (!app) return <Yukleniyor />;

  const required: DocType[] = app.ucretli ? ["EK1", "EK2", "EXCEL"] : ["EK1"];
  const editable = STUDENT_EDITABLE.has(app.status);

  return (
    <div className="space-y-5">
      <div>
        <BackLink href="/basvurular">Staj bilgileri</BackLink>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-3xl font-extrabold tracking-tight">
            {app.donem} yaz stajı
          </h1>
          <StatusBadge status={app.status} />
        </div>
        {app.firma_adi && (
          <p className="mt-1 flex flex-wrap gap-x-4 gap-y-0.5 text-sm text-muted-foreground">
            <span className="font-medium text-foreground">{app.firma_adi}</span>
            {app.baslama_tarihi && app.bitis_tarihi && <span>{trDay(app.baslama_tarihi)} – {trDay(app.bitis_tarihi)}</span>}
            <span>{app.ucretli ? "Ücretli" : "Ücretsiz"} staj</span>
          </p>
        )}
      </div>

      <ErrorNote message={error} />
      <StageNote app={app} />

      <div className="grid items-start gap-4 lg:grid-cols-[1.6fr_1fr]">
      <div className="space-y-4">
      <section aria-labelledby="belgeler" className="rounded-3xl border bg-card p-5">
        <h2 id="belgeler" className="font-semibold">Belgeler</h2>
        {editable && (
          <div className="mt-3 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-nusha-mavi px-4 py-3">
            <p className="min-w-0 flex-1 basis-64 text-sm">
              {app.ucretli ? "EK-1, EK-2 ve Excel'i" : "EK-1'i"} sitede doldurun, PDF&apos;i imza ve kaşe için indirin, imzalı halini aşağıdan yükleyin.
            </p>
            <Link href={`/basvurular/${app.id}/form`} className={btn}>Formları doldur</Link>
          </div>
        )}
        <ul className="mt-3 space-y-3">
          {required.map((t) => (
            <DocSlot key={t} app={app} type={t} editable={editable} onDone={(d) => { setError(null); setTries(0); setApp(d); }} onError={setError} />
          ))}
        </ul>
      </section>

      {(DEFTER_STAGE.has(app.status) || app.status === "DEFTER_KABUL_EDILDI" || app.status === "TAMAMLANDI") && (
        <DefterSection app={app} onDone={(d) => { setError(null); setApp(d); }} onError={setError} />
      )}

      <AuditSection app={app} waiting={waiting} editable={editable} onChange={setApp} />
      </div>

      <section aria-labelledby="gecmis" className="rounded-3xl border bg-card p-5">
        <h2 id="gecmis" className="font-semibold">Süreç geçmişi</h2>
        <ol className="mt-3 space-y-3 border-l border-border pl-5">
          {[...app.history].reverse().map((h, i) => (
            <li key={i} className="relative">
              <span className="absolute -left-[25px] top-1.5 h-2 w-2 rounded-full bg-primary" aria-hidden />
              <p className="text-sm">
                <span className="font-medium">{STATUS[h.new_status].label}</span>
                <span className="ml-2 text-xs text-muted-foreground">{trDate(h.created_at)}</span>
              </p>
              {h.note && <p className="text-sm text-muted-foreground">{h.note}</p>}
            </li>
          ))}
        </ol>
      </section>
      </div>
    </div>
  );
}

/** EK-1 yüklendi ama bu sürüm için henüz denetim sonucu yok ve hata notu düşülmedi. */
function awaitingAudit(app: ApplicationDetail): boolean {
  if (app.status !== "YUKLENDI") return false;
  const ek1 = latest(app, "EK1");
  if (!ek1 || app.son_denetim?.document_id === ek1.id) return false;
  const last = app.history.at(-1)?.note ?? "";
  return !last.startsWith("YZ ön denetimi yapılamadı");
}

function latest(app: ApplicationDetail, type: DocType) {
  return app.documents.filter((d) => d.doc_type === type).sort((a, b) => b.version - a.version)[0];
}

function StageNote({ app }: { app: ApplicationDetail }) {
  const last = [...app.history].reverse().find((h) => h.new_status === app.status)?.note ?? "";
  const approval = latest(app, "ONAY_BELGESI");
  const box = "rounded-3xl border p-5 text-sm";
  switch (app.status) {
    case "DUZELTME_ISTENDI":
      return (
        <div role="alert" className={`${box} border-amber-300 bg-amber-50 text-amber-950`}>
          <p className="font-medium">Komisyon düzeltme istedi</p>
          <p className="mt-1">{last.replace(/^Komisyon düzeltme istedi:\s*/, "")}</p>
          <p className="mt-2 text-amber-800">Belgeyi düzeltip yeni sürümünü yükleyin.</p>
        </div>
      );
    case "ONAYLANDI":
      return <p className={`${box} border-emerald-200 bg-emerald-50 text-emerald-900`}>Başvurunuz komisyonca onaylandı; staj bürosuna gönderilmeyi bekliyor. Belgeler artık değiştirilemez.</p>;
    case "BUROYA_GONDERILDI":
      return <p className={`${box} border-violet-200 bg-violet-50 text-violet-900`}>Başvurunuz staj bürosuna iletildi. Okul onay belgesi hazırlanınca burada görünecek.</p>;
    case "OKUL_ONAYI_VERILDI":
      return (
        <div className={`${box} border-emerald-300 bg-emerald-50 text-emerald-950`}>
          <p className="font-medium">Okul onay belgeniz hazır</p>
          <p className="mt-1">Belgeyi firmanıza gösterin. İşe başlamadan e-Devlet&apos;ten sigorta (SGK) girişinizin yapıldığını kontrol edin.</p>
          {approval && (
            <Button className="mt-3" onClick={() => api.openDocument(app.id, approval.id)}>
              Onay belgesini aç (sürüm {approval.version})
            </Button>
          )}
        </div>
      );
    case "DEFTER_YUKLENDI":
      return <p className={`${box} border-sky-200 bg-sky-50 text-sky-900`}>Staj defteriniz komisyonun incelemesinde. Sayfa düzeltmesi istenirse burada görünecek.</p>;
    case "DEFTER_DUZELTME_ISTENDI":
      return (
        <div role="alert" className={`${box} border-amber-300 bg-amber-50 text-amber-950`}>
          <p className="font-medium">Defterinizde düzeltme istendi</p>
          <p className="mt-1">Aşağıda belirtilen sayfaları düzeltip yalnız bu sayfaları, aynı sırayla tek PDF olarak yükleyin.</p>
        </div>
      );
    case "DEFTER_KABUL_EDILDI":
      return <p className={`${box} border-emerald-200 bg-emerald-50 text-emerald-900`}>Staj defteriniz komisyonca kabul edildi. Sicil fişi kontrolünden sonra staj süreciniz tamamlanacak.</p>;
    case "TAMAMLANDI":
      return (
        <div role="status" className={`${box} border-transparent bg-primary text-primary-foreground`}>
          <p className="font-medium">Staj süreciniz tamamlandı</p>
          <p className="mt-1 opacity-85">
            Staj süreciniz staj komisyonu tarafından tamamlanmıştır, danışmanınızın not girişi beklenmektedir.
          </p>
        </div>
      );
    default:
      return null;
  }
}

function DefterSection({ app, onDone, onError }: {
  app: ApplicationDetail; onDone: (a: ApplicationDetail) => void; onError: (m: string) => void;
}) {
  const [busy, setBusy] = useState(false);
  const d = app.defter;
  const talep = d?.acik_talep;
  const fixing = app.status === "DEFTER_DUZELTME_ISTENDI" && talep;
  const canFull = DEFTER_STAGE.has(app.status);

  async function send(e: React.ChangeEvent<HTMLInputElement>, fn: (f: File) => Promise<ApplicationDetail>) {
    const f = e.target.files?.[0];
    e.target.value = "";
    if (!f) return;
    setBusy(true);
    try {
      onDone(await fn(f));
    } catch (err) {
      onError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="defter" className="space-y-3 rounded-3xl border bg-card p-5">
      <h2 id="defter" className="font-semibold">Staj defteri</h2>
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-muted px-4 py-3">
        <div className="min-w-0">
          <p className="font-medium">{DOC.DEFTER.label}</p>
          {d ? (
            <p className="text-xs text-muted-foreground">sürüm {d.version}, {d.sayfa_sayisi} sayfa</p>
          ) : (
            <p className="text-xs text-amber-700">Staj bitince defterinizi tarayıp tek PDF olarak yükleyin.</p>
          )}
        </div>
        <div className="flex gap-2">
          {d && (
            <Button variant="outline" onClick={() => api.openDocument(app.id, d.document_id).catch((e) => onError(e.message))}>
              Aç
            </Button>
          )}
          {canFull && (
            <label className={`${btnGhost} cursor-pointer ${busy ? "pointer-events-none opacity-50" : ""}`}>
              {busy ? "Yükleniyor…" : (d ? "Tüm defteri yeniden yükle" : "Defteri yükle")}
              <input type="file" accept={DOC.DEFTER.accept} className="sr-only" disabled={busy}
                     onChange={(e) => send(e, (f) => api.uploadDefter(app.id, f))} aria-label="Staj defteri yükle" />
            </label>
          )}
        </div>
      </div>

      {fixing && (
        <div className="rounded-lg border border-amber-300 bg-card p-4 text-sm">
          <p className="font-medium text-amber-950">
            Kabul edilmeyen sayfalar: <span className="tabular-nums">{talep.sayfalar.join(", ")}</span>
          </p>
          <p className="mt-1 text-foreground">Komisyon notu: {talep.aciklama}</p>
          <p className="mt-2 text-muted-foreground">
            Yükleyeceğiniz PDF tam {talep.sayfalar.length} sayfa olmalı; sistem bunları defterdeki yerlerine koyar.
          </p>
          <label className={`${btn} mt-3 cursor-pointer ${busy ? "pointer-events-none opacity-50" : ""}`}>
            {busy ? "Yükleniyor…" : `Düzeltilmiş ${talep.sayfalar.length} sayfayı yükle`}
            <input type="file" accept={DOC.DEFTER.accept} className="sr-only" disabled={busy}
                   onChange={(e) => send(e, (f) => api.uploadDefterPages(app.id, f))} aria-label="Düzeltilmiş sayfaları yükle" />
          </label>
        </div>
      )}
    </section>
  );
}

function DocSlot({ app, type, editable, onDone, onError }: {
  app: ApplicationDetail; type: DocType; editable: boolean;
  onDone: (a: ApplicationDetail) => void; onError: (m: string) => void;
}) {
  const [busy, setBusy] = useState(false);
  const doc = latest(app, type);
  const meta = DOC[type];

  async function upload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setBusy(true);
    try {
      onDone(await api.upload(app.id, type, file));
    } catch (err) {
      onError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-muted px-4 py-3">
      <div className="min-w-0">
        <p className="font-medium">{meta.label}</p>
        {doc ? (
          <p className="truncate text-xs text-muted-foreground">
            {doc.original_name}, sürüm {doc.version}, {trDate(doc.uploaded_at)}
          </p>
        ) : (
          <p className="text-xs text-amber-700">Eksik — {meta.hint}</p>
        )}
      </div>
      <div className="flex gap-2">
        {doc && (
          <Button variant="outline" onClick={() => api.openDocument(app.id, doc.id).catch((e) => onError(e.message))}>
            Aç
          </Button>
        )}
        {editable && (
          <label className={`${btnGhost} cursor-pointer ${busy ? "pointer-events-none opacity-50" : ""}`}>
            {busy ? "Yükleniyor…" : doc ? "Yeni sürüm yükle" : "Yükle"}
            <input type="file" accept={meta.accept} className="sr-only" onChange={upload} disabled={busy}
                   aria-label={`${meta.label} yükle`} />
          </label>
        )}
      </div>
    </li>
  );
}

function AuditSection({ app, waiting, editable, onChange }: {
  app: ApplicationDetail; waiting: boolean; editable: boolean; onChange: (a: ApplicationDetail) => void;
}) {
  const run = app.son_denetim;
  if (waiting) {
    return (
      <section className="rounded-lg border border-sky-200 bg-sky-50 p-4 text-sm text-sky-900" aria-live="polite">
        EK-1 ön denetimden geçiyor… Sayfa kendini yenileyecek.
      </section>
    );
  }
  if (!run) return null;

  const hatali = run.results.filter((r) => r.verdict === "yanlış");
  const belirsiz = run.results.filter((r) => r.verdict === "belirsiz");
  const itirazli = new Set(app.itirazlar.filter((o) => o.run_id === run.id).map((o) => o.rule_no));

  return (
    <section aria-labelledby="denetim" className="space-y-4 rounded-3xl border bg-card p-5">
      <div className="flex items-baseline justify-between">
        <h2 id="denetim" className="font-semibold">Ön denetim sonucu</h2>
        <span className="text-xs text-muted-foreground">{trDate(run.created_at)}</span>
      </div>

      {hatali.length === 0 ? (
        <p className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
          Hatalı madde bulunmadı.{belirsiz.length > 0 && ` ${belirsiz.length} maddeye komisyon bakacak.`}
        </p>
      ) : (
        <div className="overflow-hidden rounded-xl border border-rose-200">
          <p className="border-b border-rose-200 bg-rose-50 px-4 py-2 text-sm font-medium text-rose-900">
            {editable
              ? <>Düzeltmeniz gereken {hatali.length} madde — düzeltip EK-1&apos;in yeni sürümünü yükleyin.</>
              : <>Ön denetimde {hatali.length} madde hatalı bulundu; kararı komisyon verdi.</>}
          </p>
          <ul className="divide-y divide-border">
            {hatali.map((r) => (
              <RuleRow key={r.rule_no} appId={app.id} r={r} objected={itirazli.has(r.rule_no)} editable={editable} onChange={onChange} />
            ))}
          </ul>
        </div>
      )}

      {belirsiz.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-amber-200">
          <p className="border-b border-amber-200 bg-amber-50 px-4 py-2 text-sm font-medium text-amber-900">
            Komisyonun elle bakacağı maddeler (sizden işlem beklenmiyor)
          </p>
          <ul className="divide-y divide-border">
            {belirsiz.map((r) => (
              <RuleRow key={r.rule_no} appId={app.id} r={r} objected={itirazli.has(r.rule_no)} editable={editable} onChange={onChange} />
            ))}
          </ul>
        </div>
      )}

      <details className="rounded-xl border">
        <summary className="cursor-pointer px-4 py-2 text-sm text-foreground">Tüm maddeler ({run.results.length})</summary>
        <table className="w-full text-left text-sm">
          <tbody className="divide-y divide-border">
            {run.results.map((r) => (
              <tr key={r.rule_no}>
                <td className="w-10 px-4 py-2 align-top tabular-nums text-muted-foreground">{r.rule_no}</td>
                <td className="py-2 pr-4 align-top">{r.title}</td>
                <td className={`whitespace-nowrap py-2 pr-4 align-top font-medium ${VERDICT[r.verdict].tone}`}>
                  {VERDICT[r.verdict].label}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}

function RuleRow({ appId, r, objected, editable, onChange }: {
  appId: number; r: RuleResult; objected: boolean; editable: boolean; onChange: (a: ApplicationDetail) => void;
}) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const canObject = editable && OBJECTABLE.has(r.rule_no) && !objected;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onChange(await api.object(appId, r.rule_no, text.trim()));
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  return (
    <li className="px-4 py-3 text-sm">
      <p className="font-medium">
        <span className="mr-2 tabular-nums text-muted-foreground">{r.rule_no}.</span>{r.title}
      </p>
      {r.reason && <p className="mt-0.5 text-muted-foreground">{r.reason}</p>}
      {objected && <p className="mt-1 text-xs font-medium text-sky-800">İtiraz edildi — komisyon belgeyi inceleyecek.</p>}
      {canObject && !open && (
        <button className="mt-2 text-xs font-medium text-foreground underline underline-offset-4" onClick={() => setOpen(true)}>
          İmza/kaşe ıslak, itiraz et
        </button>
      )}
      {canObject && open && (
        <form onSubmit={submit} className="mt-2 space-y-2">
          <Textarea value={text} onChange={(e) => setText(e.target.value)} maxLength={500} rows={2} placeholder="Kısa açıklama (isteğe bağlı)" aria-label="İtiraz açıklaması" />
          <ErrorNote message={error} />
          <div className="flex gap-2">
            <Button disabled={busy}>İtirazı gönder</Button>
            <Button variant="outline" type="button" onClick={() => setOpen(false)}>Vazgeç</Button>
          </div>
        </form>
      )}
    </li>
  );
}
