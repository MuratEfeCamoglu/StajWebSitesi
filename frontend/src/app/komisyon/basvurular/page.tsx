"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { ErrorNote } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { StatusBadge } from "@/components/StatusBadge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { api, type AppStatus, type ApplicationListItem, type Batch, type TopluAktarSonuc } from "@/lib/api";
import { REVIEWABLE, trDate } from "@/lib/labels";

const TABS: { key: string; label: string; match: (s: AppStatus) => boolean }[] = [
  { key: "karar", label: "Karar bekleyen", match: (s) => REVIEWABLE.has(s) },
  { key: "onayli", label: "Büroya gönderilecek", match: (s) => s === "ONAYLANDI" },
  { key: "buro", label: "Büroda", match: (s) => s === "BUROYA_GONDERILDI" },
  { key: "okul", label: "Okul onayı verildi", match: (s) => s === "OKUL_ONAYI_VERILDI" },
  { key: "defter", label: "Defter", match: (s) => s === "DEFTER_YUKLENDI" || s === "DEFTER_DUZELTME_ISTENDI" },
  { key: "hazir", label: "Tamamlanmaya hazır", match: (s) => s === "DEFTER_KABUL_EDILDI" },
  { key: "tamam", label: "Tamamlandı", match: (s) => s === "TAMAMLANDI" },
  { key: "hepsi", label: "Tümü", match: () => true },
];

export default function Page() {
  return <Suspense><KomisyonListe /></Suspense>;
}

/** Seçilerek toplu işlenebilen durum: büro gönderimi ya da final aktarım. */
const BULK: Record<string, AppStatus> = { onayli: "ONAYLANDI", hazir: "DEFTER_KABUL_EDILDI" };

function KomisyonListe() {
  const params = useSearchParams();
  const [apps, setApps] = useState<ApplicationListItem[] | null>(null);
  const [tab, setTab] = useState(() => TABS.some((t) => t.key === params.get("sekme")) ? params.get("sekme")! : "karar");
  const [q, setQ] = useState("");
  const [aktar, setAktar] = useState<TopluAktarSonuc | null>(null);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [error, setError] = useState<string | null>(null);
  const [sent, setSent] = useState<Batch | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => api.list(q.trim() || undefined).then(setApps).catch((e) => setError(e.message)), [q]);
  useEffect(() => {
    const t = setTimeout(load, 250);
    return () => clearTimeout(t);
  }, [load]);

  const current = TABS.find((t) => t.key === tab)!;
  const rows = useMemo(() => (apps ?? []).filter((a) => current.match(a.status)), [apps, current]);
  const bulk = BULK[tab];
  const selectable = rows.filter((a) => a.status === bulk);
  const allSelected = selectable.length > 0 && selectable.every((a) => selected.has(a.id));

  function toggle(id: number) {
    setSelected((s) => {
      const n = new Set(s);
      if (n.has(id)) n.delete(id);
      else n.add(id);
      return n;
    });
  }

  async function send() {
    const ids = [...selected];
    if (!confirm(`${ids.length} başvuru tek Excel dosyasında staj bürosuna e-postalanacak. Gönderilsin mi?`)) return;
    setBusy(true);
    setError(null);
    try {
      setSent(await api.createBatch(ids));
      setSelected(new Set());
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function complete() {
    const ids = [...selected];
    if (!confirm(`${ids.length} staj tamamlanacak ve öğrenciler danışman listesine aktarılacak. Onaylıyor musunuz?`)) return;
    setBusy(true);
    setError(null);
    try {
      setAktar(await api.completeBatch(ids));
      setSelected(new Set());
      await load();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const adOf = (id: number) => apps?.find((a) => a.id === id)?.ogrenci.ad_soyad ?? `#${id}`;

  return (
    <Tabs value={tab} onValueChange={(v) => { setTab(v); setSelected(new Set()); }} className="gap-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="baslik">Staj başvuruları</h1>
        <div className="flex w-full flex-wrap items-center gap-2 sm:w-auto">
          <Input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ad, numara, e-posta, firma ara"
                 aria-label="Başvurularda ara" className="w-full sm:w-64" />
          {tab === "onayli" && (
            <Button disabled={busy || selected.size === 0} onClick={send}>
              {busy ? "Gönderiliyor…" : `Seçilenleri büroya gönder (${selected.size})`}
            </Button>
          )}
          {tab === "hazir" && (
            <Button disabled={busy || selected.size === 0} onClick={complete}>
              {busy ? "Aktarılıyor…" : `Seçilenleri onayla ve aktar (${selected.size})`}
            </Button>
          )}
        </div>
      </div>

      <div className="-mx-(--kenar) overflow-x-auto px-(--kenar) [scrollbar-width:none]">
      <TabsList variant="line" className="w-max justify-start gap-6 p-0 pb-1.5 group-data-horizontal/tabs:h-auto xl:w-auto">
        {TABS.map((t) => (
          <TabsTrigger key={t.key} value={t.key} className="flex-none px-0 py-1.5 text-base after:bg-primary">
            {t.label} <span className="tabular-nums opacity-70">{(apps ?? []).filter((a) => t.match(a.status)).length}</span>
          </TabsTrigger>
        ))}
      </TabsList>
      </div>

      <TabsContent value={tab} className="space-y-4">
      {sent && (
        <p role="status" className="rounded-lg bg-emerald-50 dark:bg-emerald-950 px-4 py-3 text-sm text-emerald-800 dark:text-emerald-200">
          Gönderim #{sent.id}: {sent.application_ids.length} başvuru {sent.recipient} adresine
          {sent.delivery === "smtp" ? " e-postalandı." : " hazırlandı (SMTP ayarı yok; ileti storage/outbox altına kaydedildi)."}
        </p>
      )}
      {aktar && (
        <div role="status" className="space-y-1 rounded-lg bg-emerald-50 dark:bg-emerald-950 px-4 py-3 text-sm text-emerald-800 dark:text-emerald-200">
          <p>{aktar.tamamlanan.length} staj tamamlandı ve danışman listesine aktarıldı.</p>
          {aktar.hatali.length > 0 && (
            <ul className="text-rose-800 dark:text-rose-200">
              {aktar.hatali.map((h) => <li key={h.application_id}>{adOf(h.application_id)}: {h.neden}</li>)}
            </ul>
          )}
        </div>
      )}
      <ErrorNote message={error} />
      {error?.includes("ayarlardan") && (
        <Link href="/komisyon/ayarlar" className="text-sm underline">Ayarlara git</Link>
      )}

      {apps === null ? (
        <p className="text-sm text-muted-foreground">Yükleniyor…</p>
      ) : rows.length === 0 ? (
        <p className="text-sm text-muted-foreground">{q.trim() ? "Aramaya uyan başvuru yok." : "Bu sekmede başvuru yok."}</p>
      ) : (
        <>
        <ul aria-label="Başvurular" className="divide-y md:hidden">
          {rows.map((a) => (
            <li key={a.id} className="relative flex gap-3 py-4">
              {a.status === bulk && (
                <input type="checkbox" aria-label={`${a.ogrenci.ad_soyad} seç`} className="relative z-10 mt-1.5 size-4 shrink-0"
                       checked={selected.has(a.id)} onChange={() => toggle(a.id)} />
              )}
              <div className="min-w-0 flex-1 space-y-1.5">
                <div className="flex items-start justify-between gap-2">
                  <Link href={`/komisyon/${a.id}`} className="font-semibold text-foreground after:absolute after:inset-0 hover:underline">
                    {a.ogrenci.ad_soyad}
                  </Link>
                  <StatusBadge status={a.status} />
                </div>
                <p className="flex flex-wrap gap-x-3 text-sm text-muted-foreground">
                  <span className="tabular-nums">{a.ogrenci.ogrenci_no}</span>
                  <span>{a.donem} {a.ucretli ? "ücretli" : "ücretsiz"}</span>
                  {a.firma_adi && <span className="min-w-0 truncate">{a.firma_adi}</span>}
                </p>
                <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
                  <Summary a={a} />
                  <span className="text-xs text-muted-foreground">{trDate(a.updated_at)}</span>
                </div>
              </div>
            </li>
          ))}
        </ul>
        <div className="hidden md:block">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-10">
                  {selectable.length > 0 && (
                    <input type="checkbox" aria-label="Tümünü seç" checked={allSelected}
                           onChange={() => setSelected(allSelected ? new Set() : new Set(selectable.map((a) => a.id)))} />
                  )}
                </TableHead>
                <TableHead>Öğrenci</TableHead>
                <TableHead>Dönem</TableHead>
                <TableHead>Firma</TableHead>
                <TableHead>Durum</TableHead>
                <TableHead>Denetim</TableHead>
                <TableHead>Güncelleme</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((a) => (
                <TableRow key={a.id} className="hover:bg-muted">
                  <TableCell>
                    {a.status === bulk && (
                      <input type="checkbox" aria-label={`${a.ogrenci.ad_soyad} seç`}
                             checked={selected.has(a.id)} onChange={() => toggle(a.id)} />
                    )}
                  </TableCell>
                  <TableCell>
                    <Link href={`/komisyon/${a.id}`} className="font-medium text-foreground hover:underline">
                      {a.ogrenci.ad_soyad}
                    </Link>
                    <span className="block text-xs tabular-nums text-muted-foreground">{a.ogrenci.ogrenci_no}</span>
                  </TableCell>
                  <TableCell>
                    {a.donem} <span className="block text-xs text-muted-foreground">{a.ucretli ? "ücretli" : "ücretsiz"}</span>
                  </TableCell>
                  <TableCell className="min-w-40 whitespace-normal">{a.firma_adi || <span className="text-muted-foreground">Girilmedi</span>}</TableCell>
                  <TableCell><StatusBadge status={a.status} /></TableCell>
                  <TableCell><Summary a={a} /></TableCell>
                  <TableCell className="text-muted-foreground">{trDate(a.updated_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
        </>
      )}
      </TabsContent>
    </Tabs>
  );
}

function Summary({ a }: { a: ApplicationListItem }) {
  if (a.status === "TASLAK") return <span className="text-muted-foreground">EK-1 yok</span>;
  const parts = [];
  if (a.hatali_maddeler.length) parts.push(<span key="h" className="text-rose-800 dark:text-rose-200">{a.hatali_maddeler.length} hatalı</span>);
  if (a.belirsiz_maddeler.length) parts.push(<span key="b" className="text-amber-800 dark:text-amber-200">{a.belirsiz_maddeler.length} bakılacak</span>);
  if (a.itiraz_sayisi) parts.push(<span key="i" className="font-medium text-sky-800 dark:text-sky-200">{a.itiraz_sayisi} itiraz</span>);
  if (!parts.length) {
    return a.denetlendi ? <span className="text-emerald-800 dark:text-emerald-200">Sorun yok</span> : <span className="text-muted-foreground">Denetlenmedi</span>;
  }
  return <span className="flex flex-wrap gap-x-2">{parts}</span>;
}
