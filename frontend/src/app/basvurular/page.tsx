"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ErrorNote, btn, input } from "@/components/Shell";
import { StatusBadge } from "@/components/StatusBadge";
import { api, type Application } from "@/lib/api";
import { donemSecenekleri, trDate } from "@/lib/labels";

export default function BasvurularPage() {
  const router = useRouter();
  const [apps, setApps] = useState<Application[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const donemler = donemSecenekleri();

  useEffect(() => {
    api.list().then(setApps).catch((e) => setError(e.message));
  }, []);

  async function create(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      const a = await api.create(String(f.get("donem")), f.get("ucretli") === "evet");
      router.push(`/basvurular/${a.id}`);
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  return (
    <div className="space-y-10">
      <section>
        <h1 className="text-xl font-semibold tracking-tight">Staj başvurularım</h1>
        {apps === null && !error && <p className="mt-4 text-sm text-stone-500">Yükleniyor…</p>}
        {apps?.length === 0 && (
          <p className="mt-4 text-sm text-stone-600">Henüz başvurunuz yok. Aşağıdan yeni başvuru başlatın.</p>
        )}
        {apps && apps.length > 0 && (
          <ul className="mt-4 divide-y divide-stone-200 overflow-hidden rounded-lg border border-stone-200 bg-white">
            {apps.map((a) => (
              <li key={a.id}>
                <Link href={`/basvurular/${a.id}`} className="flex items-center justify-between px-4 py-3 hover:bg-stone-50">
                  <div>
                    <p className="font-medium">
                      {a.donem} yaz stajı <span className="font-normal text-stone-500">· {a.ucretli ? "ücretli" : "ücretsiz"}</span>
                    </p>
                    <p className="text-xs text-stone-500">Son güncelleme {trDate(a.updated_at)}</p>
                  </div>
                  <StatusBadge status={a.status} />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="rounded-lg border border-stone-200 bg-white p-5">
        <h2 className="font-semibold">Yeni başvuru</h2>
        <form onSubmit={create} className="mt-4 grid gap-4 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
          <label className="text-sm">
            <span className="mb-1 block font-medium text-stone-700">Akademik yıl</span>
            <select name="donem" className={input} defaultValue={donemler[0]}>
              {donemler.map((d) => <option key={d}>{d}</option>)}
            </select>
          </label>
          <fieldset className="text-sm">
            <legend className="mb-1 font-medium text-stone-700">Firma ücret ödeyecek mi?</legend>
            <div className="flex gap-4 py-2">
              <label className="flex items-center gap-1.5"><input type="radio" name="ucretli" value="hayir" defaultChecked /> Hayır</label>
              <label className="flex items-center gap-1.5"><input type="radio" name="ucretli" value="evet" /> Evet</label>
            </div>
          </fieldset>
          <button className={btn} disabled={busy}>Başvuru başlat</button>
        </form>
        <p className="mt-3 text-xs text-stone-500">Ücretli stajda EK-1&apos;e ek olarak EK-2 ve Excel tablosu istenir.</p>
        <div className="mt-3"><ErrorNote message={error} /></div>
      </section>
    </div>
  );
}
