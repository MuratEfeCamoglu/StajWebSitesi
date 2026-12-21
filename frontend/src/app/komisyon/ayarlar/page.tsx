"use client";

import { useEffect, useState } from "react";
import { ErrorNote, btn, input } from "@/components/Shell";
import { api } from "@/lib/api";

export default function Ayarlar() {
  const [value, setValue] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.settings().then((s) => setValue(s.buro_eposta ?? "")).catch((e) => setError(e.message));
  }, []);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setSaved(false);
    try {
      setValue((await api.saveSettings(value ?? "")).buro_eposta);
      setSaved(true);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <div className="max-w-lg space-y-5">
      <h1 className="text-xl font-semibold tracking-tight">Ayarlar</h1>
      <form onSubmit={save} className="space-y-3 rounded-lg border border-stone-200 bg-white p-5">
        <label className="block text-sm">
          <span className="mb-1 block font-medium text-stone-700">Staj bürosu e-posta adresi</span>
          <input type="email" required className={input} value={value ?? ""} disabled={value === null}
                 onChange={(e) => { setValue(e.target.value); setSaved(false); }} placeholder="staj-burosu@ornek.edu.tr" />
        </label>
        <p className="text-xs text-stone-500">Onaylanan başvuruların toplu Excel dosyası bu adrese gönderilir.</p>
        <ErrorNote message={error} />
        {saved && <p role="status" className="text-sm text-emerald-700">Kaydedildi.</p>}
        <button className={btn} disabled={value === null}>Kaydet</button>
      </form>
    </div>
  );
}
