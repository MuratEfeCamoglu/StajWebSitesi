"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { BackLink, ErrorNote } from "@/components/Shell";
import { Kase } from "@/components/Kase";
import { TemaDugmesi } from "@/components/TemaDugmesi";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { api, homeFor, token, type Role } from "@/lib/api";
import { DEMO_HESAPLAR, DEMO_PAROLA } from "@/lib/demo";

/** ?next=/basvurular gibi bir iç adres verildiyse oraya, yoksa rolün ana sayfasına. */
function afterLogin(role: Role) {
  const next = new URLSearchParams(window.location.search).get("next");
  return next?.startsWith("/") && !next.startsWith("//") ? next : homeFor(role);
}

export default function GirisPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"giris" | "kayit">("giris");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Kullanıcı formu doldururken uyuyan backend açılsın.
  useEffect(() => { api.uyandir(); }, []);

  async function demoLogin(email: string) {
    setError(null);
    setBusy(true);
    try {
      const res = await api.login(email, DEMO_PAROLA);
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
    <main className="kap grid flex-1 content-start gap-x-[clamp(3rem,9vw,10rem)] gap-y-10 py-6 lg:grid-cols-[1.15fr_1fr] lg:content-center lg:py-12">
      <section className="flex flex-col gap-8 lg:justify-between">
        <div className="flex items-center justify-between">
          <BackLink href="/">Staj bilgi sayfası</BackLink>
          <TemaDugmesi />
        </div>
        <div>
          <h1 className="dev-baslik">Staj Otomasyonu</h1>
          <p className="mt-4 max-w-[34ch] text-lg text-muted-foreground">Ders projesi. Yalnız sahte verilerle kullanın.</p>
        </div>
        <Kase className="hidden w-[clamp(11rem,17vw,16rem)] text-primary lg:block" />
        <div>
          <h2 className="font-semibold">Demo hızlı giriş</h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {DEMO_HESAPLAR.map((d) => (
              <Button key={d.email} variant="outline" size="lg" type="button" disabled={busy} onClick={() => demoLogin(d.email)} className="flex-1 px-3 sm:flex-none sm:px-5">
                {d.label}
              </Button>
            ))}
          </div>
        </div>
      </section>

      <section className="w-full max-w-lg lg:self-center">
      <Tabs value={mode} onValueChange={(m) => { setMode(m as typeof mode); setError(null); }} >
        <TabsList className="w-full group-data-horizontal/tabs:h-11 sm:group-data-horizontal/tabs:h-10">
          <TabsTrigger value="giris">Giriş</TabsTrigger>
          <TabsTrigger value="kayit">Öğrenci kaydı</TabsTrigger>
        </TabsList>
        <TabsContent value={mode}>
      <form onSubmit={submit} className="mt-5 space-y-5">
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
