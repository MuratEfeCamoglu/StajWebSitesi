"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Download } from "lucide-react";
import { BackLink, ErrorNote, Yukleniyor, btn, useUser } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { api, type ApplicationDetail, type FormVerisi } from "@/lib/api";
import { demoBasvuru } from "@/lib/demo";
import { STUDENT_EDITABLE } from "@/lib/labels";
import { dogrulananTc } from "@/lib/tc";

type Alan = {
  ad: keyof FormVerisi; etiket: string; ipucu?: string; tip?: "text" | "date" | "number" | "email" | "tel" | "evethayir";
  istege?: boolean; genis?: boolean; max?: number; varsayilan?: string;
};

const OGRENCI: Alan[] = [
  { ad: "uyruk", etiket: "Uyruk", max: 40, varsayilan: "T.C." },
  { ad: "dogum_tarihi", etiket: "Doğum tarihi", tip: "date" },
  { ad: "telefon", etiket: "Cep telefonu", tip: "tel", max: 25, ipucu: "0532 123 45 67" },
  { ad: "onceki_stajlar", etiket: "Daha önce kabul edilen stajlar", istege: true, max: 80, ipucu: "Örn. 20 gün donanım stajı" },
];
const STAJ_YERI: Alan[] = [
  { ad: "firma_adi", etiket: "Firma adı", genis: true, max: 120 },
  { ad: "faaliyet_alani", etiket: "Faaliyet alanı", max: 80, ipucu: "Örn. yazılım geliştirme" },
  { ad: "firma_eposta", etiket: "Firma e-postası", tip: "email", max: 80 },
  { ad: "firma_telefon", etiket: "Firma telefonu", tip: "tel", max: 40 },
  { ad: "firma_faks", etiket: "Faks", tip: "tel", istege: true, max: 25 },
  { ad: "calisan_sayisi", etiket: "Çalışan sayısı", tip: "number" },
  { ad: "muhendis_sayisi", etiket: "Mühendis sayısı", tip: "number" },
  { ad: "muhendis_alani", etiket: "Mühendislerin alanı", max: 60, ipucu: "Örn. Bilgisayar" },
  { ad: "yurt_disi", etiket: "Yurt dışı stajı mı?", tip: "evethayir" },
];
const STAJ: Alan[] = [
  { ad: "baslama_tarihi", etiket: "Başlama tarihi", tip: "date" },
  { ad: "bitis_tarihi", etiket: "Bitiş tarihi", tip: "date" },
  { ad: "staj_turu", etiket: "Staj türü", max: 60, ipucu: "Örn. yazılım stajı" },
  { ad: "staj_gun_sayisi", etiket: "İş günü sayısı", tip: "number", varsayilan: "20" },
  { ad: "cumartesi", etiket: "Cumartesi çalışılıyor mu?", tip: "evethayir" },
  { ad: "onay_tarihi", etiket: "Formu imzalayacağınız tarih", tip: "date" },
];
const YETKILI: Alan[] = [
  { ad: "yetkili_ad_soyad", etiket: "Adı soyadı", max: 80 },
  { ad: "yetkili_unvan", etiket: "Görev unvanı", max: 80 },
  { ad: "yetkili_eposta", etiket: "E-posta", tip: "email", max: 80 },
  { ad: "yetkili_telefon", etiket: "Telefon", tip: "tel", max: 40 },
];
const UCRET: Alan[] = [
  { ad: "vergi_no", etiket: "Vergi numarası", max: 11 },
  { ad: "sgk_no", etiket: "Firma SGK numarası", istege: true, max: 40, ipucu: "Boşsa firma elle yazar" },
  { ad: "vergi_dairesi", etiket: "Vergi dairesi", max: 60 },
  { ad: "firma_adresi", etiket: "Firma adresi", genis: true, max: 160 },
  { ad: "banka", etiket: "Firmanın bankası / şubesi", max: 60 },
  { ad: "iban", etiket: "Firmanın IBAN'ı", max: 40, ipucu: "TR…" },
  { ad: "ucret", etiket: "Stajyere ödenecek ücret (TL)", tip: "number" },
];

/** EK-1, EK-2 ve Excel için tek form: bilgiler bir kez girilir, PDF'ler imza ve kaşe için indirilir. */
export default function StajFormu() {
  const { id } = useParams<{ id: string }>();
  const appId = Number(id);
  const user = useUser();
  const [app, setApp] = useState<ApplicationDetail | null>(null);
  const [veri, setVeri] = useState<Partial<FormVerisi>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  /** Son kaydın sonucu; formda değişiklik yapılınca silinir (indirme kayıtlı bilgilerle yapılır). */
  const [sonuc, setSonuc] = useState<{ uyarilar: string[]; tc: string } | null>(null);
  const sonucRef = useRef<HTMLElement>(null);

  useEffect(() => {
    Promise.all([api.get(appId), api.form(appId)])
      .then(([a, f]) => { setVeri(f.veri); setApp(a); })
      .catch((e) => setError(e.message));
  }, [appId]);

  useEffect(() => {
    sonucRef.current?.focus({ preventScroll: true });
    sonucRef.current?.scrollIntoView({ block: "start", behavior: "instant" });
  }, [sonuc]);

  if (!app) return error ? <ErrorNote message={error} /> : <Yukleniyor />;
  const geri = <BackLink href={`/basvurular/${appId}`}>Başvuru</BackLink>;
  if (!STUDENT_EDITABLE.has(app.status)) {
    return <div className="space-y-4">{geri}<p>Başvurunuz onaylandığı için formlar artık değiştirilemez.</p></div>;
  }

  async function kaydet(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const tc = String(f.get("tc_kimlik_no"));
    const body: Record<string, unknown> = { tc_kimlik_no: tc };
    for (const a of [...OGRENCI, ...STAJ_YERI, ...STAJ, ...YETKILI, ...(app!.ucretli ? UCRET : [])]) {
      const v = String(f.get(a.ad) ?? "");
      body[a.ad] = a.tip === "evethayir" ? v === "evet" : a.tip === "number" ? Number(v) : v;
    }
    setBusy(true);
    setError(null);
    try {
      const r = await api.saveForm(appId, body);
      setApp(r.basvuru);
      setSonuc({ uyarilar: r.uyarilar, tc });
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function indir(tur: "EK1" | "EK2") {
    setError(null);
    try {
      await api.downloadForm(appId, tur, sonuc!.tc);
    } catch (err) {
      setError((err as Error).message);
    }
  }

  return (
    <div className="bolumler">
      <div>
        {geri}
        <h1 className="mt-2 baslik">Staj formlarını doldur</h1>
        <p className="mt-3 max-w-prose text-lg text-muted-foreground">
          {app.ucretli
            ? "Bilgileri bir kez girin; EK-1, EK-2 ve Excel tablosu birlikte hazırlanır. Excel başvurunuza kendiliğinden eklenir, PDF'leri imza ve kaşe için indirirsiniz."
            : "Bilgileri girin, dolu EK-1'i indirin. Size yalnız imza ve kaşe kalır."}
        </p>
      </div>

      <form onSubmit={kaydet} onChange={() => setSonuc(null)} className="bolumler">
        <Bolum baslik="Öğrenci" alanlar={OGRENCI} veri={veri}>
          <p className="text-sm sm:col-span-2">{user?.ad_soyad}, {user?.ogrenci_no}, {user?.email}</p>
          <label className="text-sm">
            <span className="mb-1 block font-medium">TC kimlik numarası</span>
            <Input name="tc_kimlik_no" inputMode="numeric" pattern="\d{11}" maxLength={11} required autoComplete="off"
                   defaultValue={dogrulananTc.get() || demoBasvuru(user?.email)?.tc} aria-describedby="tc-not" />
            <span id="tc-not" className="mt-1 block text-xs text-muted-foreground">Taslakta saklanmaz, sonraki girişinizde yeniden sorulur.</span>
          </label>
        </Bolum>
        <Bolum baslik="Staj yeri" alanlar={STAJ_YERI} veri={veri} />
        <Bolum baslik="Staj" alanlar={STAJ} veri={veri} />
        <Bolum baslik="İşveren veya yetkili" alanlar={YETKILI} veri={veri} />
        {app.ucretli && <Bolum baslik="Ücret bilgileri (EK-2 ve Excel)" alanlar={UCRET} veri={veri} />}
        {(error || !sonuc) && (
          <div className="bolum-izgara">
            <div className="space-y-4 lg:col-start-2">
              <ErrorNote message={error} />
              {!sonuc && <Button size="lg" className="w-full sm:w-auto" disabled={busy}>{busy ? "Hazırlanıyor…" : "Kaydet ve formları hazırla"}</Button>}
            </div>
          </div>
        )}
      </form>

      {sonuc && (
        <section ref={sonucRef} tabIndex={-1} aria-labelledby="hazir" className="bolum-izgara scroll-mt-24 outline-none">
          <h2 id="hazir" className="ara-baslik"><span className="vurgu">Formlarınız hazır</span></h2>
          <div className="max-w-prose space-y-5">
          {sonuc.uyarilar.length > 0 && (
            <div className="rounded-lg bg-amber-950 p-4 text-amber-200">
              <p className="font-medium">Tarihleri kontrol edin, komisyon düzeltme isteyebilir:</p>
              <ul className="mt-1 list-disc pl-5">{sonuc.uyarilar.map((u) => <li key={u}>{u}</li>)}</ul>
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            <Button onClick={() => indir("EK1")}><Download aria-hidden /> EK-1 PDF indir</Button>
            {app.ucretli && <Button onClick={() => indir("EK2")}><Download aria-hidden /> EK-2 PDF indir</Button>}
          </div>
          <ol className="list-decimal space-y-1 pl-5">
            <li>PDF&apos;i yazdırın, öğrenci onayı bölümünü imzalayın.</li>
            <li>Firmaya imzalatıp kaşeletin.</li>
            <li>Tarayıp başvuru sayfasından yükleyin.</li>
          </ol>
          {app.ucretli && <p>Excel tablosu başvurunuza eklendi; ayrıca yüklemeniz gerekmez.</p>}
          <Link href={`/basvurular/${appId}`} className={btn}>İmzalı formu yükle</Link>
          </div>
        </section>
      )}
    </div>
  );
}

function Bolum({ baslik, alanlar, veri, children }: {
  baslik: string; alanlar: Alan[]; veri: Partial<FormVerisi>; children?: React.ReactNode;
}) {
  return (
    <fieldset className="min-w-0">
      <legend className="sr-only">{baslik}</legend>
      <div className="bolum-izgara">
      <h2 className="ara-baslik lg:sticky lg:top-24 lg:self-start" aria-hidden>{baslik}</h2>
      <div className="grid max-w-4xl gap-x-6 gap-y-5 sm:grid-cols-2">
        {children}
        {alanlar.map((a) => {
          const v = veri[a.ad];
          return (
            <label key={a.ad} className={`text-sm ${a.genis ? "sm:col-span-2" : ""}`}>
              <span className="mb-1 block font-medium">
                {a.etiket}{a.istege && <span className="font-normal text-muted-foreground"> (varsa)</span>}
              </span>
              {a.tip === "evethayir" ? (
                <NativeSelect className="w-full" name={a.ad} defaultValue={v ? "evet" : "hayir"}>
                  <option value="hayir">Hayır</option>
                  <option value="evet">Evet</option>
                </NativeSelect>
              ) : (
                <Input name={a.ad} type={a.tip ?? "text"} required={!a.istege} maxLength={a.max} placeholder={a.ipucu}
                       defaultValue={v == null ? a.varsayilan : String(v)}
                       {...(a.tip === "number" ? { min: a.ad === "ucret" ? 0.01 : 1, step: a.ad === "ucret" ? 0.01 : 1 } : {})} />
              )}
            </label>
          );
        })}
      </div>
      </div>
    </fieldset>
  );
}
