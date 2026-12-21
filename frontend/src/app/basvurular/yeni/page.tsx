"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ErrorNote, btn, input, useUser } from "@/components/Shell";
import { api } from "@/lib/api";
import { donemSecenekleri } from "@/lib/labels";

/** Staj başvurusu (gereksinim §3.3): önce kimlik doğrulama, başarılıysa başvuru formu. */
export default function YeniBasvuru() {
  const router = useRouter();
  const user = useUser();
  const [kod, setKod] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const donemler = donemSecenekleri();

  async function dogrula(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      setKod((await api.kimlikDogrula(String(f.get("password")), String(f.get("tc")))).dogrulama);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function gonder(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      const a = await api.create({
        donem: String(f.get("donem")), ucretli: f.get("ucretli") === "evet", firma_adi: String(f.get("firma")),
        baslama_tarihi: String(f.get("baslama")), bitis_tarihi: String(f.get("bitis")), dogrulama: kod!,
      });
      router.push(`/basvurular/${a.id}`);
    } catch (err) {
      const m = (err as Error).message;
      if (m.includes("kimlik doğrulaması")) setKod(null);  // süresi dolmuş: yeniden doğrula
      setError(m);
      setBusy(false);
    }
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <Link href="/basvurular" className="text-sm text-slate-500 hover:text-slate-900">← Staj bilgileri</Link>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-900">Staj başvurusu</h1>
      </div>

      {!kod ? (
        <form onSubmit={dogrula} className="space-y-4 rounded-xl border border-slate-200 bg-white shadow-sm p-5">
          <div>
            <h2 className="font-semibold">1. Kimlik doğrulama</h2>
            <p className="mt-1 text-sm text-slate-600">
              Başvuru formu yalnız kimliği doğrulanan öğrenciye açılır. TC kimlik numaranız saklanmaz; yalnız
              özeti hesabınıza bağlanır ve sonraki başvurularda aynı numara istenir.
            </p>
          </div>
          <p className="text-sm text-slate-700">{user?.ad_soyad} · {user?.ogrenci_no}</p>
          <label className="block text-sm">
            <span className="mb-1 block font-medium text-slate-700">TC kimlik numarası</span>
            <input name="tc" className={input} inputMode="numeric" pattern="\d{11}" maxLength={11} required
                   autoComplete="off" placeholder="11 haneli" />
          </label>
          <label className="block text-sm">
            <span className="mb-1 block font-medium text-slate-700">Parolanız</span>
            <input name="password" type="password" className={input} required autoComplete="current-password" />
          </label>
          <ErrorNote message={error} />
          <button className={btn} disabled={busy}>{busy ? "Doğrulanıyor…" : "Kimliğimi doğrula"}</button>
        </form>
      ) : (
        <form onSubmit={gonder} className="space-y-4 rounded-xl border border-slate-200 bg-white shadow-sm p-5">
          <div>
            <h2 className="font-semibold">2. Başvuru formu</h2>
            <p role="status" className="mt-1 text-sm text-emerald-700">Kimliğiniz doğrulandı (15 dakika geçerli).</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="text-sm">
              <span className="mb-1 block font-medium text-slate-700">Akademik yıl</span>
              <select name="donem" className={input} defaultValue={donemler[0]}>
                {donemler.map((d) => <option key={d}>{d}</option>)}
              </select>
            </label>
            <fieldset className="text-sm">
              <legend className="mb-1 font-medium text-slate-700">Firma ücret ödeyecek mi?</legend>
              <div className="flex gap-4 py-2">
                <label className="flex items-center gap-1.5"><input type="radio" name="ucretli" value="hayir" defaultChecked /> Hayır</label>
                <label className="flex items-center gap-1.5"><input type="radio" name="ucretli" value="evet" /> Evet</label>
              </div>
            </fieldset>
            <label className="text-sm sm:col-span-2">
              <span className="mb-1 block font-medium text-slate-700">Firma adı</span>
              <input name="firma" className={input} required minLength={2} maxLength={200} />
            </label>
            <label className="text-sm">
              <span className="mb-1 block font-medium text-slate-700">Başlama tarihi</span>
              <input name="baslama" type="date" className={input} required />
            </label>
            <label className="text-sm">
              <span className="mb-1 block font-medium text-slate-700">Bitiş tarihi</span>
              <input name="bitis" type="date" className={input} required />
            </label>
          </div>
          <p className="text-xs text-slate-500">
            Staj en az 20 iş günü olmalı ve akademik takvimdeki yaz dönemine sığmalı. Sonraki adımda EK-1 formunu
            yüklersiniz; ücretli stajda EK-2 ve Excel tablosu da istenir.
          </p>
          <ErrorNote message={error} />
          <button className={btn} disabled={busy}>{busy ? "Gönderiliyor…" : "Başvuruyu oluştur"}</button>
        </form>
      )}
    </div>
  );
}
