"use client";

import { useCallback, useEffect, useState } from "react";
import { ErrorNote, btn, btnGhost, input } from "@/components/Shell";
import { api, type Donem, type Kaynak, type Kullanici } from "@/lib/api";
import { trDay } from "@/lib/labels";

const card = "space-y-3 rounded-xl border border-slate-200 bg-white shadow-sm p-5";

/** Sistem ayarları (§3.11): büro e-postası, chatbot kaynakları, staj dönemleri, kullanıcılar. */
export default function Ayarlar() {
  return (
    <div className="max-w-3xl space-y-6">
      <h1 className="text-2xl font-bold tracking-tight text-slate-900">Ayarlar</h1>
      <BuroEposta />
      <Kaynaklar />
      <Donemler />
      <Kullanicilar />
    </div>
  );
}

function BuroEposta() {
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
    <form onSubmit={save} className={card}>
      <h2 className="font-semibold">Staj bürosu</h2>
      <label className="block text-sm">
        <span className="mb-1 block font-medium text-slate-700">E-posta adresi</span>
        <input type="email" required className={input} value={value ?? ""} disabled={value === null}
               onChange={(e) => { setValue(e.target.value); setSaved(false); }} placeholder="staj-burosu@ornek.edu.tr" />
      </label>
      <p className="text-xs text-slate-500">Onaylanan başvuruların toplu Excel dosyası bu adrese gönderilir.</p>
      <ErrorNote message={error} />
      {saved && <p role="status" className="text-sm text-emerald-700">Kaydedildi.</p>}
      <button className={btn} disabled={value === null}>Kaydet</button>
    </form>
  );
}

const KAYNAK_AD: Record<Kaynak["ad"], { label: string; hint: string }> = {
  yonerge: { label: "Staj yönergesi", hint: "Chatbot ve giriş sayfası bu metni kullanır (Markdown)." },
  sss: { label: "Sıkça sorulan sorular", hint: "Her soru \"S: …\" satırı, hemen altında \"C: …\" satırı; sorular arasında boş satır." },
};

function Kaynaklar() {
  const [items, setItems] = useState<Kaynak[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api.kaynaklar().then(setItems).catch((e) => setError(e.message)); }, []);

  return (
    <section className={card}>
      <h2 className="font-semibold">Chatbot bilgi kaynakları</h2>
      <ErrorNote message={error} />
      {items === null ? <p className="text-sm text-slate-500">Yükleniyor…</p> : items.map((k) => (
        <KaynakForm key={`${k.ad}-${k.ozel}`} k={k} onSaved={(n) => setItems((xs) => xs!.map((x) => (x.ad === n.ad ? n : x)))} />
      ))}
    </section>
  );
}

function KaynakForm({ k, onSaved }: { k: Kaynak; onSaved: (k: Kaynak) => void }) {
  const [metin, setMetin] = useState(k.metin);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function save(value: string | null) {
    setBusy(true);
    setError(null);
    setMsg(null);
    try {
      onSaved(await api.saveKaynak(k.ad, value));
      setMsg(value === null ? "Varsayılan metne dönüldü." : "Kaydedildi.");
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-2 border-t border-slate-100 pt-3 first-of-type:border-0 first-of-type:pt-0">
      <div className="flex items-center justify-between gap-2">
        <label htmlFor={`kaynak-${k.ad}`} className="text-sm font-medium text-slate-700">{KAYNAK_AD[k.ad].label}</label>
        <span className="text-xs text-slate-500">{k.ozel ? "komisyon tarafından düzenlendi" : "varsayılan metin"}</span>
      </div>
      <textarea id={`kaynak-${k.ad}`} rows={8} value={metin} onChange={(e) => setMetin(e.target.value)}
                className={`${input} font-mono text-xs`} />
      <p className="text-xs text-slate-500">{KAYNAK_AD[k.ad].hint}</p>
      <ErrorNote message={error} />
      {msg && <p role="status" className="text-sm text-emerald-700">{msg}</p>}
      <div className="flex gap-2">
        <button className={btn} disabled={busy || !metin.trim() || metin === k.metin} onClick={() => save(metin)}>Kaydet</button>
        {k.ozel && (
          <button className={btnGhost} disabled={busy} onClick={() => confirm("Düzenlenen metin silinip varsayılana dönülsün mü?") && save(null)}>
            Varsayılana dön
          </button>
        )}
      </div>
    </div>
  );
}

function Donemler() {
  const [items, setItems] = useState<Donem[] | null>(null);
  const [form, setForm] = useState({ egitim_yili: "", butunleme_bitis: "", guz_baslangic: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api.donemler().then(setItems).catch((e) => setError(e.message)); }, []);

  async function run(fn: () => Promise<Donem[]>) {
    setBusy(true);
    setError(null);
    try {
      setItems(await fn());
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  function edit(d: Donem) {
    setForm({ egitim_yili: d.egitim_yili, butunleme_bitis: d.butunleme_bitis, guz_baslangic: d.guz_baslangic ?? "" });
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    await run(() => api.saveDonem({ ...form, guz_baslangic: form.guz_baslangic || null }));
    setForm({ egitim_yili: "", butunleme_bitis: "", guz_baslangic: "" });
  }

  return (
    <section className={card}>
      <h2 className="font-semibold">Yaz stajı dönemleri</h2>
      <p className="text-xs text-slate-500">
        Staj, bütünleme sınavlarının bitiminden sonra başlar ve güz döneminden önce biter. Ön denetim ve chatbot bu
        tarihleri kullanır.
      </p>
      <ErrorNote message={error} />
      {items === null ? <p className="text-sm text-slate-500">Yükleniyor…</p> : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="py-1 pr-3">Eğitim yılı</th><th className="py-1 pr-3">Bütünleme bitişi</th>
                <th className="py-1 pr-3">Güz başlangıcı</th><th className="py-1 pr-3">Staj aralığı</th><th />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {items.map((d) => (
                <tr key={d.egitim_yili}>
                  <td className="py-1.5 pr-3 tabular-nums">{d.egitim_yili}</td>
                  <td className="py-1.5 pr-3">{trDay(d.butunleme_bitis)}</td>
                  <td className="py-1.5 pr-3">{d.guz_baslangic ? trDay(d.guz_baslangic) : "—"}</td>
                  <td className="py-1.5 pr-3 text-slate-600">
                    {trDay(d.en_erken_baslama)} – {d.en_gec_bitis ? trDay(d.en_gec_bitis) : "—"}
                  </td>
                  <td className="whitespace-nowrap py-1.5 text-right">
                    <button className="text-xs underline" onClick={() => edit(d)}>Düzenle</button>
                    {d.ozel && (
                      <button className="ml-2 text-xs text-rose-700 underline" disabled={busy}
                              onClick={() => run(() => api.resetDonem(d.egitim_yili))}>
                        Varsayılana dön
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <form onSubmit={save} className="grid gap-2 border-t border-slate-100 pt-3 text-sm sm:grid-cols-4 sm:items-end">
        <label>
          <span className="mb-1 block text-slate-700">Eğitim yılı</span>
          <input required pattern="\d{4}-\d{2}" placeholder="2026-27" className={input} value={form.egitim_yili}
                 onChange={(e) => setForm({ ...form, egitim_yili: e.target.value })} />
        </label>
        <label>
          <span className="mb-1 block text-slate-700">Bütünleme bitişi</span>
          <input required type="date" className={input} value={form.butunleme_bitis}
                 onChange={(e) => setForm({ ...form, butunleme_bitis: e.target.value })} />
        </label>
        <label>
          <span className="mb-1 block text-slate-700">Güz başlangıcı</span>
          <input type="date" className={input} value={form.guz_baslangic}
                 onChange={(e) => setForm({ ...form, guz_baslangic: e.target.value })} />
        </label>
        <button className={btn} disabled={busy}>Dönemi kaydet</button>
      </form>
    </section>
  );
}

const ROL = { komisyon: "Komisyon", danisman: "Danışman" };

function Kullanicilar() {
  const [items, setItems] = useState<Kullanici[] | null>(null);
  const [form, setForm] = useState({ email: "", ad_soyad: "", role: "komisyon" as "komisyon" | "danisman", password: "" });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(() => api.kullanicilar().then(setItems).catch((e) => setError(e.message)), []);
  useEffect(() => { load(); }, [load]);

  async function run(fn: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await fn();
      await load();
      return true;
    } catch (e) {
      setError((e as Error).message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function create(e: React.FormEvent) {
    e.preventDefault();
    if (await run(() => api.createKullanici(form))) setForm({ email: "", ad_soyad: "", role: "komisyon", password: "" });
  }


  return (
    <section className={card}>
      <h2 className="font-semibold">Kullanıcılar ve roller</h2>
      <ErrorNote message={error} />
      {items === null ? <p className="text-sm text-slate-500">Yükleniyor…</p> : (
        <>
          <ul className="divide-y divide-slate-100 text-sm">
            {items.map((u) => (
              <li key={u.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                <span>
                  <span className="font-medium">{u.ad_soyad}</span>{" "}
                  <span className="text-slate-500">{u.email}</span>
                </span>
                <select aria-label={`${u.ad_soyad} rolü`} value={u.role} disabled={busy}
                        onChange={(e) => run(() => api.setRol(u.id, e.target.value as "komisyon" | "danisman"))}
                        className="rounded-md border border-slate-300 px-2 py-1 text-sm">
                  <option value="komisyon">{ROL.komisyon}</option>
                  <option value="danisman">{ROL.danisman}</option>
                </select>
              </li>
            ))}
          </ul>
          <p className="text-xs text-slate-500">Öğrenciler kendileri kayıt olur; burada yalnızca personel hesapları yönetilir.</p>
        </>
      )}
      <form onSubmit={create} className="grid gap-2 border-t border-slate-100 pt-3 text-sm sm:grid-cols-2">
        <input required placeholder="Ad soyad" aria-label="Ad soyad" className={input} value={form.ad_soyad}
               onChange={(e) => setForm({ ...form, ad_soyad: e.target.value })} />
        <input required type="email" placeholder="E-posta" aria-label="E-posta" className={input} value={form.email}
               onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <input required type="password" minLength={8} placeholder="Geçici parola (en az 8)" aria-label="Geçici parola"
               className={input} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <select aria-label="Rol" value={form.role} className={input}
                onChange={(e) => setForm({ ...form, role: e.target.value as "komisyon" | "danisman" })}>
          <option value="komisyon">{ROL.komisyon}</option>
          <option value="danisman">{ROL.danisman}</option>
        </select>
        <button className={`${btn} sm:col-span-2 sm:justify-self-start`} disabled={busy}>Kullanıcı ekle</button>
      </form>
    </section>
  );
}
