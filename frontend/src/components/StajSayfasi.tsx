"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Download, Upload } from "lucide-react";
import { Bolum } from "@/components/Bolum";
import { ChatWidget } from "@/components/ChatWidget";
import { Kase } from "@/components/Kase";
import { StajCizgisi } from "@/components/StajCizgisi";
import { TemaDugmesi } from "@/components/TemaDugmesi";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { api, homeFor, token, type Bilgi, type Tatil, type User } from "@/lib/api";
import { DEMO_HESAPLAR } from "@/lib/demo";

/** Ders projesi: gerçek kişi yerine demo komisyon hesabı gösterilir. */
const KOMISYON_EPOSTA = DEMO_HESAPLAR[1].email;

/** Herkese açık staj sayfası: öğrenci, danışman, komisyon giriş yapmadan her bilgiye ulaşır.
 *  Giriş yalnız başvuru yapmak / panel için gerekir. */

const ADIMLAR = [
  ["Staj yeri bul", "Yazılım/donanım alanında çalışan ve sorumlu mühendisi olan bir işyeri. Uygunluğa komisyon karar verir."],
  ["Formları doldur", "Yaz stajında EK-1'i, ücretliyse EK-2 ve EK-3'ü sitede doldur, PDF'i indir. İşyeri ıslak imza + kaşe basar."],
  ["Sistemden başvur", "Başlangıçtan en geç 15, en erken 30 gün önce. Belgeleri yükle, staj komisyonu kontrol eder."],
  ["Onay ve SGK", "Komisyon onaylar, fakülte SGK girişini yapar. Başlamadan 3 gün önce e-Devlet'te 4A belgesini kontrol et."],
  ["Staj, defter, vlog", "Her gün için en az 1 defter sayfası (işyeri imzalı), en az 10 dakikalık vlog."],
  ["Teslim", "Defter ve sicil fişinin taraması siteye yüklenir; fişin aslı kapalı zarfla elden. Yaz stajında yeni dönem başladıktan sonra 1 ay içinde."],
] as const;

type YonergeBolumu = { baslik: string; maddeler: string[]; paragraf: string[] };

/** yonerge.md → bölümler ("## başlık", "N. madde", düz paragraf). */
function bolumler(md: string): YonergeBolumu[] {
  const out: YonergeBolumu[] = [];
  for (const raw of md.split("\n")) {
    const line = raw.trim().replaceAll("`", "");
    if (!line || line.startsWith("# ")) continue;
    if (line.startsWith("## ")) out.push({ baslik: line.slice(3), maddeler: [], paragraf: [] });
    else if (out.length && /^\d+\.\s/.test(line)) out[out.length - 1].maddeler.push(line.replace(/^\d+\.\s/, ""));
    else if (out.length) out[out.length - 1].paragraf.push(line);
  }
  return out;
}

/** ilkBilgi: Vercel'de önbelleğe alınmış içerik; backend uyurken de sayfa dolu açılır. */
export function StajSayfasi({ ilkBilgi }: { ilkBilgi: Bilgi | null }) {
  const [bilgi, setBilgi] = useState(ilkBilgi);
  const [hata, setHata] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    // Önbellek dolu olsa da çağrılır: içeriği tazeler ve girişten önce backend'i uyandırır.
    api.bilgi().then(setBilgi).catch((e) => setHata(e.message));
    if (token.get()) api.me().then(setUser).catch(() => token.clear());
  }, []);

  const basvuru = user?.role === "ogrenci" ? "/basvurular" : "/giris?next=/basvurular";

  return (
    <>
      <header className="sticky top-0 z-20 bg-background/90 backdrop-blur-md">
        <div className="kap flex h-16 items-center justify-between gap-4">
          <span className="text-lg leading-tight font-bold tracking-tight">BAÜN Bilgisayar Müh. Staj</span>
          <nav aria-label="Sayfa bölümleri" className="flex items-center gap-6 text-sm">
            {[["#surec", "Süreç"], ["#belgeler", "Belgeler"], ["#tatiller", "Tatiller"], ["#kurallar", "Kurallar"], ["#sss", "Sorular"]].map(([h, l]) => (
              <a key={h} href={h} className="hidden font-medium text-muted-foreground hover:text-foreground md:inline">{l}</a>
            ))}
            <TemaDugmesi className="-mr-4" />
            <Button asChild>
              {user ? <Link href={homeFor(user.role)}>Panelime git</Link> : <Link href="/giris">Giriş yap</Link>}
            </Button>
          </nav>
        </div>
      </header>

      <main className="kap flex-1 overflow-x-clip pb-20">
        <div className="relative pt-[clamp(2rem,6vw,6rem)]">
          <h1 className="dev-baslik max-w-[14ch]">Zorunlu stajın tamamı, tek sayfada</h1>
          <Kase className="pointer-events-none absolute top-[clamp(2rem,5vw,5rem)] right-0 hidden w-[clamp(11rem,21vw,21rem)] text-primary md:block" />
          <div className="mt-[clamp(1.5rem,3vw,2.5rem)] flex flex-wrap items-end gap-x-12 gap-y-6">
            <p className="max-w-[34ch] text-lg text-muted-foreground sm:text-xl">
              Kuralları oku, formu indir, başvurunu yap. Bilgi almak için giriş gerekmez.
            </p>
            <div className="grid w-full gap-2 sm:flex sm:w-auto">
              <Button asChild size="lg"><Link href={basvuru}><Upload aria-hidden /> Staj başvurusu yap</Link></Button>
              <Button asChild size="lg" variant="outline"><a href="#belgeler"><Download aria-hidden /> Formları indir</a></Button>
            </div>
          </div>
        </div>
        <div className="mt-[clamp(2.5rem,6vw,5.5rem)]"><StajCizgisi /></div>

        <div className="bolumler mt-[clamp(3rem,7vw,7rem)]">
          <Bolum baslik="Son tarihler">
            <dl className="grid gap-x-12 gap-y-8 sm:grid-cols-2 xl:grid-cols-3">
              {[
                ["Yaz stajı başvuruları", "1 Haziran – 15 Temmuz", null],
                ["Dönem içi staj başvurusu", "Her ayın 10'una kadar", null],
                ["Defter ve sicil fişi teslimi", "1 ay içinde", "2027 yaz stajı evrakı, güz dönemi başladıktan sonra 1 ay içinde teslim edilir. Kesin gün bölüm sayfasında duyurulur."],
              ].map(([ad, zaman, not]) => (
                <div key={ad}>
                  <dt className="text-muted-foreground">{ad}</dt>
                  <dd className="mt-1">
                    <span className="text-2xl leading-snug font-bold tracking-tight">{zaman}</span>
                    {not && <span className="mt-2 block text-sm text-muted-foreground">{not}</span>}
                  </dd>
                </div>
              ))}
            </dl>
          </Bolum>

          <Bolum id="surec" baslik="Adım adım süreç" aciklama="Başvuru ve defter yükleme için okul e-postanla giriş yaparsın.">
            <ol className="grid gap-x-12 gap-y-8 sm:grid-cols-2 xl:grid-cols-3">
              {ADIMLAR.map(([b, a], i) => (
                <li key={b} className="grid grid-cols-[2.25rem_minmax(0,1fr)]">
                  <span className="text-3xl leading-none font-bold tabular-nums text-primary" aria-hidden>{i + 1}</span>
                  <div>
                    <h3 className="text-lg leading-tight font-semibold">{b}</h3>
                    <p className="mt-1.5 text-muted-foreground">{a}</p>
                  </div>
                </li>
              ))}
            </ol>
          </Bolum>

          {hata && !bilgi && <p role="alert" className="rounded-lg bg-rose-50 dark:bg-rose-950 px-4 py-3 text-rose-800 dark:text-rose-200">Bilgiler yüklenemedi: {hata}</p>}
          {!bilgi && !hata && (
            <div role="status" className="space-y-4">
              <span className="sr-only">Yükleniyor…</span>
              <Skeleton className="h-6 w-1/3 bg-secondary" /><Skeleton className="h-6 bg-secondary" /><Skeleton className="h-6 w-4/5 bg-secondary" />
            </div>
          )}

          {bilgi && (
            <>
              <Bolum id="belgeler" baslik="Belgeler ve formlar" aciklama="Kaynak: ceng.balikesir.edu.tr/staj. Resmî sayfadaki güncel sürüm esastır.">
                <ul className="grid gap-x-12 md:grid-cols-2">
                  {bilgi.belgeler.map((b) => (
                    <li key={b.dosya} className="border-b">
                      <a href={api.belgeUrl(b.dosya)} className="group flex h-full items-center gap-3 py-3.5 font-medium hover:text-primary">
                        <Download className="size-4 shrink-0 text-primary" aria-hidden />
                        <span className="min-w-0 flex-1 underline-offset-4 group-hover:underline">{b.ad}</span>
                        <span className="shrink-0 text-sm font-normal text-muted-foreground">{b.dosya.split(".").pop()?.toUpperCase()}</span>
                      </a>
                    </li>
                  ))}
                </ul>
              </Bolum>
              <Bolum baslik="Yaz stajı dönemleri"><Takvim metin={bilgi.takvim} /></Bolum>
              <Bolum id="tatiller" baslik="Resmî, millî ve dinî tatiller"><Tatiller liste={bilgi.tatiller} /></Bolum>
              <Bolum id="kurallar" baslik="Kurallar">
                <Accordion type="single" collapsible defaultValue="0" className="max-w-4xl">
                  {bolumler(bilgi.yonerge).map((b, i) => (
                    <AccordionItem key={b.baslik} value={String(i)}>
                      <AccordionTrigger>{b.baslik}</AccordionTrigger>
                      <AccordionContent className="max-w-prose text-base">
                        {b.paragraf.map((p) => <p key={p} className="text-muted-foreground">{p}</p>)}
                        <ul className="list-disc space-y-1.5 pl-5">
                          {b.maddeler.map((m) => <li key={m}>{m}</li>)}
                        </ul>
                      </AccordionContent>
                    </AccordionItem>
                  ))}
                </Accordion>
              </Bolum>
              <Bolum id="sss" baslik="Sık sorulan sorular" aciklama="Yanıtı bulamadın mı? Sağ alttaki asistana yaz.">
                <Accordion type="single" collapsible className="max-w-4xl">
                  {bilgi.sss.map((q) => (
                    <AccordionItem key={q.soru} value={q.soru}>
                      <AccordionTrigger>{q.soru}</AccordionTrigger>
                      <AccordionContent className="max-w-prose text-base text-muted-foreground">{q.yanit}</AccordionContent>
                    </AccordionItem>
                  ))}
                </Accordion>
              </Bolum>
            </>
          )}

          <Bolum baslik="İletişim">
            <ul className="flex flex-wrap gap-x-12 gap-y-4 text-lg">
              {["Staj komisyonu", "SGK ve sigorta"].map((ad) => (
                <li key={ad}><span className="block text-base text-muted-foreground">{ad}</span><a className="break-all underline underline-offset-4 hover:text-primary" href={`mailto:${KOMISYON_EPOSTA}`}>{KOMISYON_EPOSTA}</a></li>
              ))}
            </ul>
          </Bolum>
        </div>
      </main>
      <footer className="kap pt-6 pb-24 text-sm text-muted-foreground sm:pb-8">Dijital Staj Otomasyonu, ders projesi</footer>
      <ChatWidget herkese={!user || user.role !== "ogrenci"} />
    </>
  );
}

const AY = new Intl.DateTimeFormat("tr-TR", { day: "numeric", month: "short", year: "numeric" });
const tarih = (iso: string) => AY.format(new Date(`${iso}T00:00:00`));
/** ISO tarihleri ve "a-b" aralıklarını okunur yazar: 2027-07-03-2027-08-01 → 3 Tem 2027 – 1 Ağu 2027. */
const okunur = (t: string) =>
  t.replace(/(\d{4}-\d{2}-\d{2})-(\d{4}-\d{2}-\d{2})/g, (_, a, b) => `${tarih(a)} – ${tarih(b)}`)
   .replace(/\d{4}-\d{2}-\d{2}/g, tarih);

/** Takvim metni: "- " ile başlayan satırlar madde, diğerleri ara başlık. */
function Takvim({ metin }: { metin: string }) {
  const satirlar = metin.split("\n").map((l) => l.trim()).filter(Boolean);
  return (
    <div className="max-w-prose space-y-3 leading-relaxed">
      {satirlar.map((l, i) =>
        l.startsWith("- ") ? (
          <p key={i}>
            {l.includes(": ") ? <><strong className="font-semibold">{l.slice(2, l.indexOf(": "))}</strong>{okunur(l.slice(l.indexOf(": ")))}</> : okunur(l.slice(2))}
          </p>
        ) : (
          <p key={i} className="text-muted-foreground">{okunur(l)}</p>
        ),
      )}
    </div>
  );
}

/** Önümüzdeki bir yılın tatilleri, yıl yıl ("23 Nisan", "9–11 Mart"). */
function Tatiller({ liste }: { liste: Tatil[] }) {
  const yillar = [...new Set(liste.map((t) => t.yil))];
  return (
    <>
      <div className="space-y-10">
        {yillar.map((y) => {
          const gunler = liste.filter((t) => t.yil === y);
          return (
            <section key={y} aria-label={`${y} tatilleri`}>
              <h3 className="text-2xl font-bold tracking-tight">
                {y}{gunler.some((t) => !t.kesin) && <span className="text-muted-foreground">*</span>}
              </h3>
              <ul className="mt-4 grid grid-cols-[repeat(auto-fill,minmax(min(100%,13rem),1fr))] gap-x-8 gap-y-5">
                {gunler.map((t) => (
                  <li key={t.tarih + t.ad}>
                    <p className="font-semibold tabular-nums">{t.tarih}{!t.kesin && "*"}</p>
                    <p>{t.ad}</p>
                    <p className="text-sm text-muted-foreground">{t.tur} tatil{t.yarim_gun && ", yarım gün"}</p>
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
      </div>
      {liste.some((t) => !t.kesin) && (
        <p className="mt-6 max-w-prose text-sm text-muted-foreground">
          * Dinî bayram tarihleri hesaplamaya dayanır; Diyanet o yılın takvimini yayımlayınca kesinleşir.
        </p>
      )}
    </>
  );
}
