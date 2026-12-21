"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { ErrorNote, btn } from "@/components/Shell";
import { StatusBadge } from "@/components/StatusBadge";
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
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Staj başvuruları</h1>
        <div className="flex flex-wrap items-center gap-2">
          <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ad, numara, e-posta, firma ara"
                 aria-label="Başvurularda ara" className="w-64 rounded-md border border-slate-300 px-3 py-1.5 text-sm" />
          {tab === "onayli" && (
            <button className={btn} disabled={busy || selected.size === 0} onClick={send}>
              {busy ? "Gönderiliyor…" : `Seçilenleri büroya gönder (${selected.size})`}
            </button>
          )}
          {tab === "hazir" && (
            <button className={btn} disabled={busy || selected.size === 0} onClick={complete}>
              {busy ? "Aktarılıyor…" : `Seçilenleri onayla ve aktar (${selected.size})`}
            </button>
          )}
        </div>
      </div>

      <div role="tablist" className="flex flex-wrap gap-1 border-b border-slate-200 text-sm">
        {TABS.map((t) => {
          const n = (apps ?? []).filter((a) => t.match(a.status)).length;
          return (
            <button key={t.key} role="tab" aria-selected={tab === t.key}
                    onClick={() => { setTab(t.key); setSelected(new Set()); }}
                    className={`-mb-px border-b-2 px-3 py-2 ${tab === t.key
                      ? "border-brand-600 font-semibold text-brand-800" : "border-transparent text-slate-500 hover:border-slate-300 hover:text-slate-900"}`}>
              {t.label} <span className="ml-1 tabular-nums text-slate-400">{n}</span>
            </button>
          );
        })}
      </div>

      {sent && (
        <p role="status" className="rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-900">
          Gönderim #{sent.id}: {sent.application_ids.length} başvuru {sent.recipient} adresine
          {sent.delivery === "smtp" ? " e-postalandı." : " hazırlandı (SMTP ayarı yok; ileti storage/outbox altına kaydedildi)."}
        </p>
      )}
      {aktar && (
        <div role="status" className="space-y-1 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-900">
          <p>{aktar.tamamlanan.length} staj tamamlandı ve danışman listesine aktarıldı.</p>
          {aktar.hatali.length > 0 && (
            <ul className="text-rose-800">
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
        <p className="text-sm text-slate-500">Yükleniyor…</p>
      ) : rows.length === 0 ? (
        <p className="text-sm text-slate-600">{q.trim() ? "Aramaya uyan başvuru yok." : "Bu sekmede başvuru yok."}</p>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="w-10 px-3 py-2">
                  {selectable.length > 0 && (
                    <input type="checkbox" aria-label="Tümünü seç" checked={allSelected}
                           onChange={() => setSelected(allSelected ? new Set() : new Set(selectable.map((a) => a.id)))} />
                  )}
                </th>
                <th className="px-3 py-2">Öğrenci</th>
                <th className="px-3 py-2">Dönem</th>
                <th className="px-3 py-2">Firma</th>
                <th className="px-3 py-2">Durum</th>
                <th className="px-3 py-2">Ön denetim</th>
                <th className="px-3 py-2">Güncelleme</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((a) => (
                <tr key={a.id} className="hover:bg-slate-50">
                  <td className="px-3 py-2">
                    {a.status === bulk && (
                      <input type="checkbox" aria-label={`${a.ogrenci.ad_soyad} seç`}
                             checked={selected.has(a.id)} onChange={() => toggle(a.id)} />
                    )}
                  </td>
                  <td className="px-3 py-2">
                    <Link href={`/komisyon/${a.id}`} className="font-medium text-slate-900 hover:underline">
                      {a.ogrenci.ad_soyad}
                    </Link>
                    <span className="block text-xs tabular-nums text-slate-500">{a.ogrenci.ogrenci_no}</span>
                  </td>
                  <td className="px-3 py-2 whitespace-nowrap">
                    {a.donem} <span className="text-slate-500">· {a.ucretli ? "ücretli" : "ücretsiz"}</span>
                  </td>
                  <td className="px-3 py-2">{a.firma_adi || <span className="text-slate-400">—</span>}</td>
                  <td className="px-3 py-2"><StatusBadge status={a.status} /></td>
                  <td className="px-3 py-2"><Summary a={a} /></td>
                  <td className="px-3 py-2 whitespace-nowrap text-slate-500">{trDate(a.updated_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function Summary({ a }: { a: ApplicationListItem }) {
  if (a.status === "TASLAK") return <span className="text-slate-400">EK-1 yok</span>;
  const parts = [];
  if (a.hatali_maddeler.length) parts.push(<span key="h" className="text-rose-700">{a.hatali_maddeler.length} hatalı</span>);
  if (a.belirsiz_maddeler.length) parts.push(<span key="b" className="text-amber-700">{a.belirsiz_maddeler.length} bakılacak</span>);
  if (a.itiraz_sayisi) parts.push(<span key="i" className="font-medium text-sky-800">{a.itiraz_sayisi} itiraz</span>);
  if (!parts.length) {
    return a.status === "YUKLENDI" ? <span className="text-slate-400">Denetim yok</span> : <span className="text-emerald-700">Sorun yok</span>;
  }
  return <span className="flex flex-wrap gap-x-2">{parts}</span>;
}
