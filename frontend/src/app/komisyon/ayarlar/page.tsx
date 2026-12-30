"use client";

import { useCallback, useEffect, useState } from "react";
import { Bolum } from "@/components/Bolum";
import { ErrorNote } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Textarea } from "@/components/ui/textarea";
import { api, type Donem, type Kaynak, type Kullanici } from "@/lib/api";
import { trDay } from "@/lib/labels";

/** Sistem ayarları (§3.11): büro e-postası, chatbot kaynakları, staj dönemleri, kullanıcılar. */
export default function Ayarlar() {
  return (
    <div className="bolumler">
      <h1 className="baslik">Ayarlar</h1>
      <BuroEposta />
      <Donemler />
      <Kaynaklar />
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
    <Bolum baslik="Staj bürosu" aciklama="Onaylanan başvuruların toplu Excel dosyası bu adrese gönderilir.">
    <form onSubmit={save} className="max-w-md space-y-4">
      <label className="block text-sm">
        <span className="mb-1 block font-medium text-foreground">E-posta adresi</span>
        <Input type="email" required value={value ?? ""} disabled={value === null}
               onChange={(e) => { setValue(e.target.value); setSaved(false); }} placeholder="staj-burosu@ornek.edu.tr" />
      </label>
      <ErrorNote message={error} />
      {saved && <p role="status" className="text-sm text-emerald-800 dark:text-emerald-200">Kaydedildi.</p>}
      <Button disabled={value === null}>Kaydet</Button>
    </form>
    </Bolum>
  );
}

const KAYNAK_AD: Record<Kaynak["ad"], { label: string; hint: string }> = {
  yonerge: { label: "Staj yönergesi", hint: "Chatbot ve giriş sayfası bu metni kullanır (Markdown)." },
  sss: { label: "Sıkça sorulan sorular", hint: "Her soru \"S: …\" satırı, hemen altında \"C: …\" satırı; sorular arasında boş satır." },
  soru_cevap: { label: "Bölüm soru-cevapları", hint: "Yalnız chatbot kullanır, ana sayfada listelenmez. Biçim: \"S: …\" satırı, hemen altında \"C: …\" satırı." },
};

function Kaynaklar() {
  const [items, setItems] = useState<Kaynak[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => { api.kaynaklar().then(setItems).catch((e) => setError(e.message)); }, []);

  return (
    <Bolum baslik="Chatbot bilgi kaynakları">
      <div className="space-y-10">
      <ErrorNote message={error} />
      {items === null ? <p className="text-sm text-muted-foreground">Yükleniyor…</p> : items.map((k) => (
        <KaynakForm key={`${k.ad}-${k.ozel}`} k={k} onSaved={(n) => setItems((xs) => xs!.map((x) => (x.ad === n.ad ? n : x)))} />
      ))}
      </div>
    </Bolum>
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
    <div className="space-y-2">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4">
        <label htmlFor={`kaynak-${k.ad}`} className="text-lg font-semibold">{KAYNAK_AD[k.ad].label}</label>
        <span className="text-xs text-muted-foreground">{k.ozel ? "komisyon tarafından düzenlendi" : "varsayılan metin"}</span>
      </div>
      <Textarea id={`kaynak-${k.ad}`} rows={8} value={metin} onChange={(e) => setMetin(e.target.value)}
                className="field-sizing-fixed font-mono text-sm md:text-sm" />
      <p className="text-xs text-muted-foreground">{KAYNAK_AD[k.ad].hint}</p>
      <ErrorNote message={error} />
      {msg && <p role="status" className="text-sm text-emerald-800 dark:text-emerald-200">{msg}</p>}
      <div className="flex gap-2">
        <Button disabled={busy || !metin.trim() || metin === k.metin} onClick={() => save(metin)}>Kaydet</Button>
        {k.ozel && (
          <Button variant="outline" disabled={busy} onClick={() => confirm("Düzenlenen metin silinip varsayılana dönülsün mü?") && save(null)}>
            Varsayılana dön
          </Button>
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
    <Bolum baslik="Yaz stajı dönemleri"
           aciklama="Staj, bütünleme sınavlarının bitiminden sonra başlar ve güz döneminden önce biter. Ön denetim ve chatbot bu tarihleri kullanır.">
      <ErrorNote message={error} />
      {items === null ? <p className="text-sm text-muted-foreground">Yükleniyor…</p> : (
        <div>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Eğitim yılı</TableHead><TableHead>Bütünleme bitişi</TableHead>
                <TableHead>Güz başlangıcı</TableHead><TableHead>Staj aralığı</TableHead><TableHead />
              </TableRow>
            </TableHeader>
            <TableBody>
              {items.map((d) => (
                <TableRow key={d.egitim_yili}>
                  <TableCell etiket="Eğitim yılı" className="font-medium tabular-nums">{d.egitim_yili}</TableCell>
                  <TableCell etiket="Bütünleme bitişi">{trDay(d.butunleme_bitis)}</TableCell>
                  <TableCell etiket="Güz başlangıcı">{d.guz_baslangic ? trDay(d.guz_baslangic) : "Girilmedi"}</TableCell>
                  <TableCell etiket="Staj aralığı" className="text-muted-foreground">
                    {trDay(d.en_erken_baslama)} – {d.en_gec_bitis ? trDay(d.en_gec_bitis) : "belirsiz"}
                  </TableCell>
                  <TableCell className="text-right">
                    <button className="py-1 text-sm font-medium text-primary underline underline-offset-4" onClick={() => edit(d)}>Düzenle</button>
                    {d.ozel && (
                      <button className="ml-3 py-1 text-sm text-rose-800 dark:text-rose-200 underline underline-offset-4" disabled={busy}
                              onClick={() => run(() => api.resetDonem(d.egitim_yili))}>
                        Varsayılana dön
                      </button>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
      <form onSubmit={save} className="mt-6 grid gap-3 text-sm sm:grid-cols-2 sm:items-end xl:grid-cols-4">
        <label>
          <span className="mb-1 block text-foreground">Eğitim yılı</span>
          <Input required pattern="\d{4}-\d{2}" placeholder="2026-27" value={form.egitim_yili}
                 onChange={(e) => setForm({ ...form, egitim_yili: e.target.value })} />
        </label>
        <label>
          <span className="mb-1 block text-foreground">Bütünleme bitişi</span>
          <Input required type="date" value={form.butunleme_bitis}
                 onChange={(e) => setForm({ ...form, butunleme_bitis: e.target.value })} />
        </label>
        <label>
          <span className="mb-1 block text-foreground">Güz başlangıcı</span>
          <Input type="date" value={form.guz_baslangic}
                 onChange={(e) => setForm({ ...form, guz_baslangic: e.target.value })} />
        </label>
        <Button disabled={busy}>Dönemi kaydet</Button>
      </form>
    </Bolum>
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
    <Bolum baslik="Kullanıcılar ve roller" aciklama="Öğrenciler kendileri kayıt olur; burada yalnızca personel hesapları yönetilir.">
      <ErrorNote message={error} />
      {items === null ? <p className="text-sm text-muted-foreground">Yükleniyor…</p> : (
          <ul className="divide-y">
            {items.map((u) => (
              <li key={u.id} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-2 py-3">
                <span>
                  <span className="font-medium">{u.ad_soyad}</span>{" "}
                  <span className="break-all text-muted-foreground">{u.email}</span>
                </span>
                <NativeSelect size="sm" aria-label={`${u.ad_soyad} rolü`} value={u.role} disabled={busy}
                        onChange={(e) => run(() => api.setRol(u.id, e.target.value as "komisyon" | "danisman"))}>
                  <option value="komisyon">{ROL.komisyon}</option>
                  <option value="danisman">{ROL.danisman}</option>
                </NativeSelect>
              </li>
            ))}
          </ul>
      )}
      <form onSubmit={create} className="mt-6 grid gap-3 text-sm sm:grid-cols-2">
        <Input required placeholder="Ad soyad" aria-label="Ad soyad" value={form.ad_soyad}
               onChange={(e) => setForm({ ...form, ad_soyad: e.target.value })} />
        <Input required type="email" placeholder="E-posta" aria-label="E-posta" value={form.email}
               onChange={(e) => setForm({ ...form, email: e.target.value })} />
        <Input required type="password" minLength={8} placeholder="Geçici parola (en az 8)" aria-label="Geçici parola" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        <NativeSelect className="w-full" aria-label="Rol" value={form.role}
                onChange={(e) => setForm({ ...form, role: e.target.value as "komisyon" | "danisman" })}>
          <option value="komisyon">{ROL.komisyon}</option>
          <option value="danisman">{ROL.danisman}</option>
        </NativeSelect>
        <Button className="sm:col-span-2 sm:justify-self-start" disabled={busy}>Kullanıcı ekle</Button>
      </form>
    </Bolum>
  );
}
