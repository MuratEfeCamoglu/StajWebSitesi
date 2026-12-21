"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { ErrorNote, btn, input } from "@/components/Shell";
import { api, homeFor, token } from "@/lib/api";

export default function GirisPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"giris" | "kayit">("giris");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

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
    <main className="mx-auto flex w-full max-w-sm flex-1 flex-col justify-center px-5 py-12">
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
