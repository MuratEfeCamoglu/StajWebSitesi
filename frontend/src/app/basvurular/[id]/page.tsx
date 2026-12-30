"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { BelgeAc } from "@/components/BelgeAc";
import { BackLink, Yukleniyor, ErrorNote, btn, btnGhost, useUser } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/StatusBadge";
import { api, type ApplicationDetail, type DocType } from "@/lib/api";
import { demoBasvuru } from "@/lib/demo";
import { DEFTER_STAGE, DOC, STATUS, STUDENT_EDITABLE, trDate, trDay } from "@/lib/labels";

export default function BasvuruDetay() {
  const { id } = useParams<{ id: string }>();
  const appId = Number(id);
  const [app, setApp] = useState<ApplicationDetail | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => api.get(appId).then(setApp).catch((e) => setError(e.message)), [appId]);
  useEffect(() => { load(); }, [load]);

  if (error && !app) return <ErrorNote message={error} />;
  if (!app) return <Yukleniyor />;

  const required: DocType[] = app.ucretli ? ["EK1", "EK2", "EXCEL"] : ["EK1"];
  const editable = STUDENT_EDITABLE.has(app.status);

  return (
    <div className="space-y-8">
      <div>
        <BackLink href="/basvurular">Staj bilgileri</BackLink>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <h1 className="baslik">
            {app.donem} yaz stajı
          </h1>
          <StatusBadge status={app.status} />
        </div>
        {app.firma_adi && (
          <p className="mt-1 flex flex-wrap gap-x-5 gap-y-0.5 text-muted-foreground">
            <span className="font-medium text-foreground">{app.firma_adi}</span>
            {app.baslama_tarihi && app.bitis_tarihi && <span>{trDay(app.baslama_tarihi)} – {trDay(app.bitis_tarihi)}</span>}
            <span>{app.ucretli ? "Ücretli" : "Ücretsiz"} staj</span>
          </p>
        )}
      </div>

      <ErrorNote message={error} />
      <StageNote app={app} />

      <div className="grid items-start gap-x-[clamp(2.5rem,6vw,7rem)] gap-y-14 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
      <div className="space-y-14">
      <section aria-labelledby="belgeler">
        <h2 id="belgeler" className="ara-baslik">Belgeler</h2>
        {editable && (
          <div className="mt-3 flex flex-wrap items-center justify-between gap-x-6 gap-y-3">
            <p className="min-w-0 max-w-prose flex-1 basis-64 text-muted-foreground">
              {app.ucretli ? "EK-1, EK-2 ve Excel'i" : "EK-1'i"} sitede doldurun, PDF&apos;i imza ve kaşe için indirin, imzalı halini aşağıdan yükleyin.
            </p>
            <Link href={`/basvurular/${app.id}/form`} className={btn}>Formları doldur</Link>
          </div>
        )}
        {editable && (
          <DemoBelgeler appId={app.id} etiket={app.ucretli ? "İmzalı EK-1, EK-2 ve Excel'i ekle" : "İmzalı EK-1'i ekle"}
                        onDone={(d) => { setError(null); setApp(d); }} onError={setError} />
        )}
        <ul className="mt-4 divide-y">
          {required.map((t) => (
            <DocSlot key={t} app={app} type={t} editable={editable} onDone={(d) => { setError(null); setApp(d); }} onError={setError} />
          ))}
        </ul>
      </section>

      {(DEFTER_STAGE.has(app.status) || app.status === "DEFTER_KABUL_EDILDI" || app.status === "TAMAMLANDI") && (
        <DefterSection app={app} onDone={(d) => { setError(null); setApp(d); }} onError={setError} />
      )}
      </div>

      <section aria-labelledby="gecmis" className="lg:sticky lg:top-24">
        <h2 id="gecmis" className="ara-baslik">Süreç geçmişi</h2>
        <ol className="mt-4 space-y-4 border-l-2 border-secondary pl-5">
          {[...app.history].reverse().map((h, i) => (
            <li key={i} className="relative">
              <span className="absolute -left-[27px] top-1.5 size-3 rounded-full bg-primary" aria-hidden />
              <p>
                <span className="font-medium">{STATUS[h.new_status].label}</span>
                <span className="block text-sm text-muted-foreground">{trDate(h.created_at)}</span>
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

function latest(app: ApplicationDetail, type: DocType) {
  return app.documents.filter((d) => d.doc_type === type).sort((a, b) => b.version - a.version)[0];
}

function StageNote({ app }: { app: ApplicationDetail }) {
  const last = [...app.history].reverse().find((h) => h.new_status === app.status)?.note ?? "";
  const approval = latest(app, "ONAY_BELGESI");
  const box = "rounded-lg px-5 py-4 [&_p]:max-w-prose";
  switch (app.status) {
    case "YUKLENDI": case "ON_DENETIM_UYGUN": case "ON_DENETIM_HATALI":
      return app.eksik_belgeler.length > 0
        ? <p className={`${box} bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200`}>Komisyonun karar verebilmesi için eksik belgeleri de yükleyin: {app.eksik_belgeler.map((t) => DOC[t].label).join(", ")}.</p>
        : <p className={`${box} bg-sky-50 dark:bg-sky-950 text-sky-800 dark:text-sky-200`}>Belgeleriniz komisyonun incelemesinde. Onay ya da düzeltme isteği burada görünecek.</p>;
    case "DUZELTME_ISTENDI":
      return (
        <div role="alert" className={`${box} bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200`}>
          <p className="font-medium">Komisyon düzeltme istedi</p>
          <p className="mt-1">{last.replace(/^Komisyon düzeltme istedi:\s*/, "")}</p>
          <p className="mt-2 text-amber-800 dark:text-amber-200">Belgeyi düzeltip yeni sürümünü yükleyin.</p>
        </div>
      );
    case "ONAYLANDI":
      return <p className={`${box} bg-emerald-50 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-200`}>Başvurunuz komisyonca onaylandı; staj bürosuna gönderilmeyi bekliyor. Belgeler artık değiştirilemez.</p>;
    case "BUROYA_GONDERILDI":
      return <p className={`${box} bg-violet-50 dark:bg-violet-950 text-violet-800 dark:text-violet-200`}>Başvurunuz staj bürosuna iletildi. Okul onay belgesi hazırlanınca burada görünecek.</p>;
    case "OKUL_ONAYI_VERILDI":
      return (
        <div className={`${box} bg-emerald-50 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-200`}>
          <p className="font-medium">Okul onay belgeniz hazır</p>
          <p className="mt-1">Belgeyi firmanıza gösterin. İşe başlamadan e-Devlet&apos;ten sigorta (SGK) girişinizin yapıldığını kontrol edin.</p>
          {approval && (
            <BelgeAc className="mt-3" appId={app.id} docId={approval.id} ad={approval.original_name} baslik="Okul onay belgesi">
              Onay belgesini aç (sürüm {approval.version})
            </BelgeAc>
          )}
        </div>
      );
    case "DEFTER_YUKLENDI":
      return <p className={`${box} bg-sky-50 dark:bg-sky-950 text-sky-800 dark:text-sky-200`}>Staj defteriniz komisyonun incelemesinde. Sayfa düzeltmesi istenirse burada görünecek.</p>;
    case "DEFTER_DUZELTME_ISTENDI":
      return (
        <div role="alert" className={`${box} bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200`}>
          <p className="font-medium">Defterinizde düzeltme istendi</p>
          <p className="mt-1">Aşağıda belirtilen sayfaları düzeltip yalnız bu sayfaları, aynı sırayla tek PDF olarak yükleyin.</p>
        </div>
      );
    case "DEFTER_KABUL_EDILDI":
      return <p className={`${box} bg-emerald-50 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-200`}>Staj defteriniz komisyonca kabul edildi. {latest(app, "SICIL_FISI") ? "Final onaydan sonra staj süreciniz tamamlanacak." : "Stajın tamamlanması için sicil fişini de yükleyin."}</p>;
    case "TAMAMLANDI":
      return (
        <div role="status" className={`${box} bg-primary text-primary-foreground`}>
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
  const canSicil = canFull || app.status === "DEFTER_KABUL_EDILDI";  // backend SICIL_STAGE ile aynı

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
    <section aria-labelledby="defter" className="space-y-3">
      <h2 id="defter" className="ara-baslik">Staj defteri ve sicil fişi</h2>
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 py-4">
        <div className="min-w-0">
          <p className="font-medium">{DOC.DEFTER.label}</p>
          {d ? (
            <p className="text-xs text-muted-foreground">sürüm {d.version}, {d.sayfa_sayisi} sayfa</p>
          ) : (
            <p className="text-sm text-amber-800 dark:text-amber-200">Staj bitince defterinizi tarayıp tek PDF olarak yükleyin.</p>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          {d && (
            <BelgeAc variant="outline" appId={app.id} docId={d.document_id} ad="staj-defteri.pdf" baslik={DOC.DEFTER.label}>Aç</BelgeAc>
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

      {canFull && <DemoBelgeler appId={app.id} etiket="Hazır defteri ekle" onDone={onDone} onError={onError} />}

      {fixing && (
        <div className="rounded-lg bg-amber-50 dark:bg-amber-950 px-5 py-4">
          <p className="font-medium text-amber-800 dark:text-amber-200">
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

      <ul>
        <DocSlot app={app} type="SICIL_FISI" editable={canSicil} onDone={onDone} onError={onError} />
      </ul>
      {canSicil && !latest(app, "SICIL_FISI") && (
        <DemoBelgeler appId={app.id} etiket="Hazır sicil fişini ekle" istek={api.demoSicilFisi} onDone={onDone} onError={onError} />
      )}
    </section>
  );
}

/** Yalnız demo öğrencide: dosya seçmeden, sahte verilerle hazırlanmış belgeleri yükler. */
function DemoBelgeler({ appId, etiket, istek = api.demoBelgeler, onDone, onError }: {
  appId: number; etiket: string; istek?: (id: number) => Promise<ApplicationDetail>; onDone: (a: ApplicationDetail) => void; onError: (m: string) => void;
}) {
  const user = useUser();
  const [busy, setBusy] = useState(false);
  if (!demoBasvuru(user?.email)) return null;

  async function ekle() {
    setBusy(true);
    try {
      onDone(await istek(appId));
    } catch (err) {
      onError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mt-4 flex flex-wrap items-center justify-between gap-x-6 gap-y-3 rounded-lg bg-secondary px-5 py-4">
      <p className="min-w-0 flex-1 basis-64">Demo hesabı: dosya seçmeden, sahte verilerle hazır belgeyi kullanabilirsiniz.</p>
      <Button variant="outline" onClick={ekle} disabled={busy}>{busy ? "Ekleniyor…" : etiket}</Button>
    </div>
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
      onDone(await (type === "SICIL_FISI" ? api.uploadSicilFisi(app.id, file) : api.upload(app.id, type, file)));
    } catch (err) {
      onError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 py-4">
      <div className="min-w-0">
        <p className="font-medium">{meta.label}</p>
        {doc ? (
          <p className="text-sm break-words text-muted-foreground">
            {doc.original_name}, sürüm {doc.version}, {trDate(doc.uploaded_at)}
          </p>
        ) : (
          <p className="text-sm text-amber-800 dark:text-amber-200">{type === "SICIL_FISI" ? "" : "Eksik. "}{meta.hint}</p>
        )}
      </div>
      <div className="flex flex-wrap gap-2">
        {doc && (type === "EXCEL" ? (
          <Button variant="outline" onClick={() => api.downloadDocument(app.id, doc.id, doc.original_name).catch((e) => onError(e.message))}>
            İndir
          </Button>
        ) : (
          <BelgeAc variant="outline" appId={app.id} docId={doc.id} ad={doc.original_name} baslik={meta.label}>Aç</BelgeAc>
        ))}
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
