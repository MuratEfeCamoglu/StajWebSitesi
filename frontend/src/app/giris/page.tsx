"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ErrorNote, btn, input } from "@/components/Shell";
import { api, homeFor, token, type Bilgi, type Role } from "@/lib/api";

// Ders projesi: seed ile gelen demo hesapları (app/seed.py).
const DEMO: { role: Role; label: string; email: string }[] = [
  { role: "komisyon", label: "Komisyon", email: "komisyon@ornek.edu.tr" },
  { role: "danisman", label: "Danışman", email: "danisman@ornek.edu.tr" },
];
const DEMO_PASSWORD = "demo1234";

export default function GirisPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"giris" | "kayit">("giris");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [bilgi, setBilgi] = useState<Bilgi | null>(null);
  const [bilgiError, setBilgiError] = useState<string | null>(null);

  useEffect(() => {
    api.bilgi().then(setBilgi, (err: Error) => setBilgiError(err.message));
  }, []);

  async function quickLogin(email: string) {
    setError(null);
    setBusy(true);
    try {
      const res = await api.login(email, DEMO_PASSWORD);
      token.set(res.token);
      router.replace(homeFor(res.role));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const get = (k: string) => String(f.get(k) ?? "").trim();
    setError(null);
    setBusy(true);
    try {
      const res =
        mode === "giris"
          ? await api.login(get("email"), get("password"))
          : await api.register({
              email: get("email"), password: get("password"), ad_soyad: get("ad_soyad"),
              ogrenci_no: get("ogrenci_no"), kvkk_onay: f.get("kvkk") === "on",
            });
      token.set(res.token);
      router.replace(homeFor(res.role));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto grid w-full max-w-6xl flex-1 gap-10 px-5 py-12 lg:grid-cols-[minmax(0,24rem)_minmax(0,1fr)]">
     <section>
      <h1 className="text-2xl font-semibold tracking-tight">Staj Otomasyonu</h1>
      <p className="mt-1 text-sm text-stone-500">Ders projesi — yalnız sahte verilerle kullanın.</p>

      <div className="mt-8 grid grid-cols-2 rounded-md border border-stone-300 bg-white p-1 text-sm" role="tablist">
        {(["giris", "kayit"] as const).map((m) => (
          <button
            key={m} role="tab" aria-selected={mode === m} type="button"
            onClick={() => { setMode(m); setError(null); }}
            className={`rounded px-3 py-1.5 ${mode === m ? "bg-stone-900 text-white" : "text-stone-600"}`}
          >
            {m === "giris" ? "Giriş" : "Öğrenci kaydı"}
          </button>
        ))}
      </div>

      <form onSubmit={submit} className="mt-6 space-y-4">
        {mode === "kayit" && (
          <>
            <Field label="Ad Soyad"><input name="ad_soyad" required className={input} autoComplete="name" /></Field>
            <Field label="Öğrenci No">
              <input name="ogrenci_no" required inputMode="numeric" pattern="\d{4}13709\d{3}" title="YYYY13709NNN biçiminde, ör. 202313709001"
                     className={input} placeholder="202313709001" />
            </Field>
          </>
        )}
        <Field label="E-posta"><input name="email" type="email" required className={input} autoComplete="email" /></Field>
        <Field label="Parola">
          <input name="password" type="password" required minLength={6} className={input}
                 autoComplete={mode === "giris" ? "current-password" : "new-password"} />
        </Field>
        {mode === "kayit" && (
          <label className="flex gap-2 text-sm text-stone-700">
            <input name="kvkk" type="checkbox" required className="mt-0.5" />
            <span>
              Kişisel verilerimin staj işlemleri için işlenmesine onay veriyorum (KVKK aydınlatma metnini okudum).
            </span>
          </label>
        )}
        <ErrorNote message={error} />
        <button className={`${btn} w-full`} disabled={busy}>
          {busy ? "Bekleyin…" : mode === "giris" ? "Giriş yap" : "Kayıt ol"}
        </button>
      </form>

      <div className="mt-8 rounded-md border border-dashed border-stone-300 p-4">
        <p className="text-sm font-medium text-stone-700">Demo hızlı giriş</p>
        <p className="mt-0.5 text-xs text-stone-500">Hazır hesaplar, parola {DEMO_PASSWORD}. Öğrenci için yukarıdan kayıt olun.</p>
        <div className="mt-3 grid grid-cols-2 gap-2">
          {DEMO.map((d) => (
            <button key={d.role} type="button" disabled={busy} onClick={() => quickLogin(d.email)}
                    className="rounded-md border border-stone-300 bg-white px-3 py-2 text-sm text-stone-800 hover:bg-stone-50 disabled:opacity-50">
              {d.label} olarak gir
            </button>
          ))}
        </div>
      </div>
     </section>

     <section aria-labelledby="belgeler" className="space-y-8">
      <h2 id="belgeler" className="text-xl font-semibold tracking-tight">Staj belgeleri</h2>
      {bilgiError && <ErrorNote message={bilgiError} />}
      {!bilgi && !bilgiError && <p className="text-sm text-stone-500">Yükleniyor…</p>}
      {bilgi && (
        <>
          <div>
            <h3 className="font-medium text-stone-900">{bilgi.yonerge_baslik}</h3>
            <ol className="mt-3 list-decimal space-y-2 pl-5 text-sm text-stone-700">
              {bilgi.yonerge.map((m, i) => <li key={i}>{m}</li>)}
            </ol>
          </div>
          <div>
            <h3 className="font-medium text-stone-900">Sık sorulan sorular</h3>
            <div className="mt-3 divide-y divide-stone-200 rounded-md border border-stone-200 bg-white">
              {bilgi.sss.map((q, i) => (
                <details key={i} className="group px-4 py-3">
                  <summary className="cursor-pointer text-sm font-medium text-stone-800">{q.soru}</summary>
                  <p className="mt-2 text-sm text-stone-600">{q.cevap}</p>
                </details>
              ))}
            </div>
          </div>
        </>
      )}
     </section>
    </main>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block text-sm">
      <span className="mb-1 block font-medium text-stone-700">{label}</span>
      {children}
    </label>
  );
}
