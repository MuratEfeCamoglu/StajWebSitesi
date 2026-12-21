"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ErrorNote, Logo, btn, input } from "@/components/Shell";
import { api, homeFor, token, type Role } from "@/lib/api";

/** ?next=/basvurular gibi bir iç adres verildiyse oraya, yoksa rolün ana sayfasına. */
function afterLogin(role: Role) {
  const next = new URLSearchParams(window.location.search).get("next");
  return next?.startsWith("/") && !next.startsWith("//") ? next : homeFor(role);
}

// Ders demosu: backend `python -m app.seed` ile oluşturulan hesaplar.
const DEMO = [
  { label: "Öğrenci", email: "ogrenci@ornek.edu.tr" },
  { label: "Komisyon", email: "komisyon@ornek.edu.tr" },
  { label: "Danışman", email: "danisman@ornek.edu.tr" },
];
const DEMO_PASSWORD = "demo1234";

export default function GirisPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"giris" | "kayit">("giris");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function demoLogin(email: string) {
    setError(null);
    setBusy(true);
    try {
      const res = await api.login(email, DEMO_PASSWORD);
      token.set(res.token);
      router.replace(afterLogin(res.role));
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
      router.replace(afterLogin(res.role));
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid flex-1 lg:grid-cols-[1fr_1.1fr]">
    <aside className="relative hidden overflow-hidden bg-brand-900 p-12 text-white lg:flex lg:flex-col lg:justify-between">
      <div aria-hidden className="absolute inset-0 opacity-70
        [background:radial-gradient(500px_300px_at_100%_0%,var(--color-brand-600),transparent),radial-gradient(400px_300px_at_0%_100%,var(--color-brand-700),transparent)]" />
      <div aria-hidden className="absolute inset-0 opacity-[0.07]
        [background-image:linear-gradient(white_1px,transparent_1px),linear-gradient(90deg,white_1px,transparent_1px)] [background-size:32px_32px]" />
      <Link href="/" className="relative flex items-center gap-2.5 font-bold">
        <Logo className="size-9 bg-white/10 ring-1 ring-white/20" /> BAÜN Bilgisayar Müh. · Staj
      </Link>
      <div className="relative space-y-5">
        <h2 className="text-4xl font-extrabold leading-tight tracking-tight">
          Staj başvurusundan defter teslimine, <span className="text-accent-400">tek yerden.</span>
        </h2>
        <ul className="space-y-3 text-brand-100">
          {["Formlar yapay zekâ ile ön denetimden geçer", "Komisyon kararları ve bildirimler anında", "Staj defteri ve sicil fişi çevrim içi teslim"].map((m) => (
            <li key={m} className="flex items-center gap-3">
              <span aria-hidden className="grid size-6 place-items-center rounded-full bg-accent-400 text-xs font-bold text-brand-950">✓</span>
              {m}
            </li>
          ))}
        </ul>
      </div>
      <p className="relative text-xs text-brand-300">Dijital Staj Otomasyonu — ders projesi</p>
    </aside>
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center px-5 py-12">
      <Link href="/" className="mb-8 text-sm font-medium text-slate-500 hover:text-brand-700">← Staj bilgi sayfası</Link>
      <h1 className="text-3xl font-bold tracking-tight text-slate-900">Staj Otomasyonu</h1>
      <p className="mt-1 text-sm text-slate-500">Ders projesi — yalnız sahte verilerle kullanın.</p>

      <section className="mt-8 rounded-xl border border-amber-200 bg-amber-50 p-4" aria-label="Demo girişi">
        <p className="text-sm font-semibold text-amber-900">Demo girişi</p>
        <div className="mt-2 grid grid-cols-3 gap-2">
          {DEMO.map((d) => (
            <button key={d.email} type="button" disabled={busy} onClick={() => demoLogin(d.email)}
                    className="rounded-lg border border-amber-300 bg-white px-2 py-1.5 text-sm font-medium text-amber-900 shadow-sm transition hover:bg-amber-100 disabled:opacity-50">
              {d.label}
            </button>
          ))}
        </div>
      </section>

      <div className="mt-6 grid grid-cols-2 rounded-lg bg-slate-100 p-1 text-sm" role="tablist">
        {(["giris", "kayit"] as const).map((m) => (
          <button
            key={m} role="tab" aria-selected={mode === m} type="button"
            onClick={() => { setMode(m); setError(null); }}
            className={`rounded-md px-3 py-1.5 font-medium transition ${mode === m ? "bg-white text-brand-800 shadow-sm" : "text-slate-600 hover:text-slate-900"}`}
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
          <label className="flex gap-2 text-sm text-slate-700">
            <input name="kvkk" type="checkbox" required className="mt-0.5" />
            <span>
              Kişisel verilerimin staj işlemleri için işlenmesine onay veriyorum (KVKK aydınlatma metnini okudum).
            </span>
          </label>
        )}
        <ErrorNote message={error} />
        <button className={`${btn} w-full py-2.5`} disabled={busy}>
          {busy ? "Bekleyin…" : mode === "giris" ? "Giriş yap" : "Kayıt ol"}
        </button>
      </form>
    </main>
    </div>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block text-sm">
      <span className="mb-1 block font-medium text-slate-700">{label}</span>
      {children}
    </label>
  );
}
