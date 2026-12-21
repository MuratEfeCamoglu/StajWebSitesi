"use client";

import { useEffect, useState } from "react";
import { ErrorNote, btnGhost } from "@/components/Shell";
import { api, type Batch } from "@/lib/api";
import { trDate } from "@/lib/labels";

export default function Gonderimler() {
  const [batches, setBatches] = useState<Batch[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.batches().then(setBatches).catch((e) => setError(e.message));
  }, []);

  return (
    <div className="space-y-5">
      <h1 className="text-2xl font-bold tracking-tight text-slate-900">Staj bürosuna gönderimler</h1>
      <ErrorNote message={error} />
      {batches?.length === 0 && (
        <p className="text-sm text-slate-600">Henüz gönderim yok. Başvurular → “Büroya gönderilecek” sekmesinden seçip gönderin.</p>
      )}
      {batches && batches.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-3 py-2">#</th>
                <th className="px-3 py-2">Tarih</th>
                <th className="px-3 py-2">Alıcı</th>
                <th className="px-3 py-2">Başvuru</th>
                <th className="px-3 py-2">Teslim</th>
                <th className="px-3 py-2" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {batches.map((b) => (
                <tr key={b.id}>
                  <td className="px-3 py-2 tabular-nums">{b.id}</td>
                  <td className="px-3 py-2 whitespace-nowrap">{trDate(b.created_at)}</td>
                  <td className="px-3 py-2">{b.recipient}</td>
                  <td className="px-3 py-2 tabular-nums">{b.application_ids.length}</td>
                  <td className="px-3 py-2 text-slate-600">{b.delivery === "smtp" ? "E-posta (SMTP)" : "Dosyaya kaydedildi (.eml)"}</td>
                  <td className="px-3 py-2 text-right">
                    <button className={btnGhost} onClick={() => api.downloadBatch(b.id).catch((e) => setError(e.message))}>
                      Excel’i indir
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
