"use client";

import { useEffect, useState } from "react";
import { ErrorNote, btn, input } from "@/components/Shell";
import { api, type Transfer } from "@/lib/api";
import { donemSecenekleri, trDate } from "@/lib/labels";

/** Komisyonun "Aktar" ettiği tamamlanan stajlar: danışmanlar OBS'ye notu buradan girer. */
export default function DanismanPage() {
  const [donem, setDonem] = useState("");
  const [rows, setRows] = useState<Transfer[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [q, setQ] = useState("");

  useEffect(() => {
    api.transfers().then(setRows).catch((e) => setError(e.message));
  }, []);

  const donemler = [...new Set([...(rows ?? []).map((r) => r.donem), ...donemSecenekleri()])].sort().reverse();
  const needle = q.trim().toLocaleLowerCase("tr");
  const shown = (rows ?? []).filter((r) => (!donem || r.donem === donem)
    && (!needle || r.ad_soyad.toLocaleLowerCase("tr").includes(needle) || r.ogrenci_no.includes(needle)));

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Tamamlanan stajlar</h1>
          <p className="text-sm text-slate-500">Komisyonun aktardığı öğrenciler. Notları OBS&apos;ye bu listeden girin.</p>
        </div>
        <button className={btn} disabled={!shown.length} onClick={() => api.downloadTransfers(donem || undefined).catch((e) => setError(e.message))}>
          Excel indir
        </button>
      </div>

      <div className="flex flex-wrap gap-3">
        <label className="text-sm">
          <span className="mb-1 block text-slate-600">Dönem</span>
          <select value={donem} onChange={(e) => setDonem(e.target.value)} className={`${input} w-40`}>
            <option value="">Tümü</option>
            {donemler.map((d) => <option key={d} value={d}>{d}</option>)}
          </select>
        </label>
        <label className="text-sm">
          <span className="mb-1 block text-slate-600">Ara</span>
          <input value={q} onChange={(e) => setQ(e.target.value)} className={`${input} w-64`} placeholder="Ad soyad veya öğrenci no" />
        </label>
      </div>

      <ErrorNote message={error} />

      {rows === null ? (
        <p className="text-sm text-slate-500">Yükleniyor…</p>
      ) : shown.length === 0 ? (
        <p className="text-sm text-slate-600">Listede öğrenci yok.</p>
      ) : (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-3 py-2">Öğrenci No</th>
                <th className="px-3 py-2">Ad Soyad</th>
                <th className="px-3 py-2">Dönem</th>
                <th className="px-3 py-2">Firma</th>
                <th className="px-3 py-2">Başlama</th>
                <th className="px-3 py-2">Bitiş</th>
                <th className="px-3 py-2">Aktarım</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {shown.map((r) => (
                <tr key={r.application_id}>
                  <td className="px-3 py-2 tabular-nums">{r.ogrenci_no}</td>
                  <td className="px-3 py-2 font-medium">{r.ad_soyad}</td>
                  <td className="px-3 py-2">{r.donem}</td>
                  <td className="px-3 py-2">{r.firma}</td>
                  <td className="px-3 py-2 tabular-nums whitespace-nowrap">{r.baslama}</td>
                  <td className="px-3 py-2 tabular-nums whitespace-nowrap">{r.bitis}</td>
                  <td className="px-3 py-2 whitespace-nowrap text-slate-500">{trDate(r.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
