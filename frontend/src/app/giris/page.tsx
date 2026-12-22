"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { BackLink, ErrorNote } from "@/components/Shell";
import { Kase } from "@/components/Kase";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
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
    <main className="mx-auto grid w-full max-w-5xl flex-1 content-center gap-3 px-3 py-4 sm:gap-4 sm:px-4 sm:py-8 lg:grid-cols-[1fr_1.1fr]">
      <section className="sayfa-gir relative flex flex-col justify-between gap-5 overflow-hidden rounded-3xl bg-primary p-5 text-primary-foreground sm:gap-8 sm:p-9">
        <div>
          <h1 className="text-3xl font-extrabold leading-tight tracking-tight sm:text-4xl">Staj Otomasyonu</h1>
          <p className="mt-1 max-w-[16rem] opacity-85 sm:mt-2 sm:max-w-none">Ders projesi. Yalnız sahte verilerle kullanın.</p>
        </div>
        <div className="pointer-events-none absolute -top-5 -right-5 opacity-25 lg:static lg:self-center lg:opacity-100">
          <Kase className="size-32 lg:size-48" />
        </div>
        <div className="relative rounded-2xl bg-nusha-sari p-4 text-foreground">
          <h2 className="font-semibold">Demo hızlı giriş</h2>
          <div className="mt-3 grid grid-cols-3 gap-2">
            {DEMO.map((d) => (
              <Button key={d.email} variant="outline" type="button" disabled={busy} onClick={() => demoLogin(d.email)} className="h-11 px-2 sm:h-9">
                {d.label}
              </Button>
            ))}
          </div>
        </div>
      </section>

      <section className="sayfa-gir rounded-3xl border bg-card p-5 [animation-delay:60ms] sm:p-9">
      <BackLink href="/">Staj bilgi sayfası</BackLink>
      <Tabs value={mode} onValueChange={(m) => { setMode(m as typeof mode); setError(null); }} className="mt-5 sm:mt-6">
        <TabsList className="w-full group-data-horizontal/tabs:h-11 sm:group-data-horizontal/tabs:h-10">
          <TabsTrigger value="giris">Giriş</TabsTrigger>
          <TabsTrigger value="kayit">Öğrenci kaydı</TabsTrigger>
        </TabsList>
        <TabsContent value={mode}>
      <form onSubmit={submit} className="mt-4 space-y-4">
        {mode === "kayit" && (
          <>
            <Field label="Ad Soyad"><Input name="ad_soyad" required autoComplete="name" /></Field>
            <Field label="Öğrenci No">
              <Input name="ogrenci_no" required inputMode="numeric" pattern="\d{4}13709\d{3}" title="YYYY13709NNN biçiminde, ör. 202313709001" placeholder="202313709001" />
            </Field>
          </>
        )}
        <Field label="E-posta"><Input name="email" type="email" required autoComplete="email" /></Field>
        <Field label="Parola">
          <Input name="password" type="password" required minLength={6}
                 autoComplete={mode === "giris" ? "current-password" : "new-password"} />
        </Field>
        {mode === "kayit" && (
          <label className="flex gap-2 text-sm text-foreground">
            <input name="kvkk" type="checkbox" required className="mt-0.5 size-4 shrink-0" />
            <span>
              Kişisel verilerimin staj işlemleri için işlenmesine onay veriyorum (KVKK aydınlatma metnini okudum).
            </span>
          </label>
        )}
        <ErrorNote message={error} />
        <Button size="lg" className="w-full" disabled={busy}>
          {busy ? "Bekleyin…" : mode === "giris" ? "Giriş yap" : "Kayıt ol"}
        </Button>
      </form>
        </TabsContent>
      </Tabs>
      </section>
    </main>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block text-sm">
      <span className="mb-1 block font-medium text-foreground">{label}</span>
      {children}
    </label>
  );
}
