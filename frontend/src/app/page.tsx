"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  CalendarClock, CalendarDays, CircleHelp, Download, FileText, Mail, NotebookPen, PackageCheck, PenLine, Route, Scale,
  Search, ShieldCheck, Upload,
} from "lucide-react";
import { ChatWidget } from "@/components/ChatWidget";
import { Kase } from "@/components/Kase";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion";
import { BentoCard, BentoGrid } from "@/components/ui/bento-grid";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { api, homeFor, token, type Bilgi, type Tatil, type User } from "@/lib/api";

/** Herkese açık staj sayfası: öğrenci, danışman, komisyon giriş yapmadan her bilgiye ulaşır.
 *  Giriş yalnız başvuru yapmak / panel için gerekir. */

const ADIMLAR = [
  [Search, "Staj yeri bul", "Yazılım/donanım alanında çalışan ve sorumlu mühendisi olan bir işyeri. Uygunluğa komisyon karar verir."],
  [PenLine, "Formları doldur", "Yaz stajında EK-1'i, ücretliyse EK-2 ve EK-3'ü sitede doldur, PDF'i indir. İşyeri ıslak imza + kaşe basar."],
  [Upload, "Sistemden başvur", "Başlangıçtan en geç 15, en erken 30 gün önce. Formlar yapay zekâ ile ön denetimden geçer."],
  [ShieldCheck, "Onay ve SGK", "Komisyon onaylar, fakülte SGK girişini yapar. Başlamadan 3 gün önce e-Devlet'te 4A belgesini kontrol et."],
  [NotebookPen, "Staj, defter, vlog", "Her gün için en az 1 defter sayfası (işyeri imzalı), en az 10 dakikalık vlog."],
  [PackageCheck, "Teslim", "Defter tek PDF olarak yüklenir; sicil fişi kapalı zarfla elden. Yaz stajında yeni dönem başladıktan sonra 1 ay içinde."],
] as const;

type Bolum = { baslik: string; maddeler: string[]; paragraf: string[] };

/** yonerge.md → bölümler ("## başlık", "N. madde", düz paragraf). */
function bolumler(md: string): Bolum[] {
  const out: Bolum[] = [];
  for (const raw of md.split("\n")) {
    const line = raw.trim().replaceAll("`", "");
    if (!line || line.startsWith("# ")) continue;
    if (line.startsWith("## ")) out.push({ baslik: line.slice(3), maddeler: [], paragraf: [] });
    else if (out.length && /^\d+\.\s/.test(line)) out[out.length - 1].maddeler.push(line.replace(/^\d+\.\s/, ""));
    else if (out.length) out[out.length - 1].paragraf.push(line);
  }
  return out;
}

export default function StajSayfasi() {
  const [bilgi, setBilgi] = useState<Bilgi | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    api.bilgi().then(setBilgi).catch((e) => setHata(e.message));
    if (token.get()) api.me().then(setUser).catch(() => token.clear());
  }, []);

  const basvuru = user?.role === "ogrenci" ? "/basvurular" : "/giris?next=/basvurular";

  return (
    <>
      <header className="sticky top-0 z-20 mx-auto w-full max-w-7xl px-4 pt-4">
        <div className="flex items-center justify-between gap-4 rounded-3xl border bg-card py-2 pl-5 pr-2">
          <span className="font-bold tracking-tight">BAÜN Bilgisayar Müh. Staj</span>
          <nav aria-label="Sayfa bölümleri" className="flex items-center gap-1 text-sm">
            {[["#surec", "Süreç"], ["#belgeler", "Belgeler"], ["#tatiller", "Tatiller"], ["#kurallar", "Kurallar"], ["#sss", "Sorular"]].map(([h, l]) => (
              <a key={h} href={h} className="hidden rounded-full px-3 py-2 font-medium text-muted-foreground hover:text-foreground md:inline">{l}</a>
            ))}
            <Button asChild className="rounded-full">
              {user ? <Link href={homeFor(user.role)}>Panelime git</Link> : <Link href="/giris">Giriş yap</Link>}
            </Button>
          </nav>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-4">
        <BentoGrid>
          <BentoCard className="overflow-hidden p-6 pb-44 sm:col-span-2 sm:p-10 lg:col-span-4 lg:row-span-2">
            <div className="flex h-full flex-col justify-between gap-10">
              <div className="max-w-xl space-y-4">
                <h1 className="text-[2.5rem] font-extrabold leading-[1.02] tracking-tight text-balance sm:text-6xl">
                  Zorunlu stajın tamamı, tek sayfada
                </h1>
                <p className="max-w-md text-base text-muted-foreground sm:text-lg">
                  Kuralları oku, formu indir, başvurunu yap. Bilgi almak için giriş gerekmez.
                </p>
              </div>
              <div className="flex flex-wrap items-end justify-between gap-6">
                <div className="space-y-3">
                  <div className="grid gap-2 sm:flex sm:flex-wrap">
                    <Button asChild size="lg"><Link href={basvuru}><Upload aria-hidden /> Staj başvurusu yap</Link></Button>
                    <Button asChild size="lg" variant="outline"><a href="#belgeler"><Download aria-hidden /> Formları indir</a></Button>
                  </div>
                  <p className="text-sm text-muted-foreground">Başvuru ve defter yükleme için okul e-postanla giriş yaparsın.</p>
                </div>
                <Kase className="absolute -right-3 -bottom-3 size-40 text-primary sm:static sm:size-52" />
              </div>
            </div>
          </BentoCard>

          <BentoCard tone="sari" title="Defter ve sicil fişi teslimi" Icon={CalendarClock} className="justify-between lg:col-span-2">
            <div>
              <p className="text-5xl font-extrabold leading-none tracking-tight">1 ay içinde</p>
              <p className="mt-3 text-sm">2027 yaz stajı evrakı, güz dönemi başladıktan sonra 1 ay içinde teslim edilir. Kesin gün bölüm sayfasında duyurulur.</p>
            </div>
          </BentoCard>

          <BentoCard tone="mavi" title="Ne zaman başvurmalı?" Icon={CalendarDays} className="justify-between lg:col-span-2">
            <div>
            <p className="mb-4 text-2xl font-bold tracking-tight">Başlangıçtan 15–30 gün önce</p>
            <div aria-hidden>
              <div className="flex h-4 gap-0.5 overflow-hidden rounded-full">
                <span className="flex-1 bg-card" /><span className="flex-1 bg-primary" /><span className="flex-1 bg-card" />
              </div>
              <div className="mt-1.5 grid grid-cols-3 text-xs font-medium">
                <span>45 gün</span><span>30 gün</span><span className="flex justify-between"><span>15 gün</span><span>Staj</span></span>
              </div>
            </div>
            </div>
          </BentoCard>

          <BentoCard tone="pembe" title="Yaz stajı başvuruları" Icon={CalendarDays} className="lg:col-span-2">
            <p className="text-2xl font-bold tracking-tight">1 Haziran – 15 Temmuz</p>
          </BentoCard>
          <BentoCard title="Dönem içi staj başvurusu" Icon={CalendarDays} className="lg:col-span-2">
            <p className="text-2xl font-bold tracking-tight">Her ayın 10&apos;una kadar</p>
          </BentoCard>
          <BentoCard tone="murekkep" title="İletişim" Icon={Mail} className="sm:col-span-2 lg:col-span-2">
            <ul className="space-y-1 text-sm">
              <li>Staj komisyonu: Hüseyin Güneş, Hüseyin Ezirmik</li>
              <li>SGK ve sigorta: <a className="font-medium underline underline-offset-4" href="mailto:mfstaj@balikesir.edu.tr">mfstaj@balikesir.edu.tr</a></li>
            </ul>
          </BentoCard>

          <BentoCard id="surec" title="Adım adım süreç" Icon={Route} className="scroll-mt-24 sm:col-span-2 lg:col-span-6">
            <ol className="grid gap-x-6 gap-y-6 sm:grid-cols-2 lg:grid-cols-6 lg:gap-x-4">
              {ADIMLAR.map(([Icon, b, a], i) => (
                <li key={b} className="relative grid grid-cols-[2.5rem_1fr] gap-x-3 lg:block">
                  {i < ADIMLAR.length - 1 && <span className="absolute top-11 -bottom-5 left-[1.2rem] w-0.5 rounded-full bg-secondary lg:hidden" aria-hidden />}
                  <div className="flex items-center gap-2">
                    <span className="grid size-10 shrink-0 place-items-center rounded-full bg-secondary text-primary"><Icon className="size-5" aria-hidden /></span>
                    {i < ADIMLAR.length - 1 && <span className="hidden h-0.5 flex-1 bg-secondary lg:block" aria-hidden />}
                  </div>
                  <div className="pt-2 lg:pt-0">
                    <p className="font-semibold lg:mt-3">{i + 1}. {b}</p>
                    <p className="mt-1 text-sm text-muted-foreground">{a}</p>
                  </div>
                </li>
              ))}
            </ol>
          </BentoCard>
        </BentoGrid>

        {hata && <p role="alert" className="mt-4 rounded-3xl bg-nusha-pembe px-5 py-4 text-sm">Bilgiler yüklenemedi: {hata}</p>}
        {!bilgi && !hata && (
          <div role="status" className="mt-4 grid gap-4 lg:grid-cols-2">
            <span className="sr-only">Yükleniyor…</span>
            <Skeleton className="h-64 rounded-3xl bg-secondary" /><Skeleton className="h-64 rounded-3xl bg-secondary" />
          </div>
        )}

        {bilgi && (
          <BentoGrid className="mt-3 lg:mt-4">
            <BentoCard id="belgeler" title="Belgeler ve formlar" Icon={FileText} className="scroll-mt-24 sm:col-span-2 lg:col-span-4">
              <ul className="grid gap-2 md:grid-cols-2">
                {bilgi.belgeler.map((b) => (
                  <li key={b.dosya}>
                    <a href={api.belgeUrl(b.dosya)}
                       className="group flex h-full items-center gap-3 rounded-xl bg-muted px-4 py-3 text-sm font-medium transition-colors hover:bg-nusha-mavi">
                      <Download className="size-4 shrink-0 text-primary" aria-hidden />
                      <span className="flex-1">{b.ad}</span>
                      <span className="shrink-0 text-xs font-normal text-muted-foreground">{b.dosya.split(".").pop()?.toUpperCase()}</span>
                    </a>
                  </li>
                ))}
              </ul>
              <p className="mt-3 text-xs text-muted-foreground">Kaynak: ceng.balikesir.edu.tr/staj. Resmî sayfadaki güncel sürüm esastır.</p>
            </BentoCard>
            <BentoCard tone="mavi" title="Yaz stajı dönemleri" Icon={CalendarDays} className="sm:col-span-2 lg:col-span-2">
              <Takvim metin={bilgi.takvim} />
            </BentoCard>

            <BentoCard id="tatiller" title="Resmî, millî ve dinî tatiller" Icon={CalendarDays} className="scroll-mt-24 sm:col-span-2 lg:col-span-6">
              <Tatiller liste={bilgi.tatiller} />
            </BentoCard>

            <BentoCard id="kurallar" title="Kurallar" Icon={Scale} className="scroll-mt-24 sm:col-span-2 lg:col-span-3">
              <Accordion type="single" collapsible defaultValue="0">
                {bolumler(bilgi.yonerge).map((b, i) => (
                  <AccordionItem key={b.baslik} value={String(i)}>
                    <AccordionTrigger>{b.baslik}</AccordionTrigger>
                    <AccordionContent>
                      {b.paragraf.map((p) => <p key={p} className="text-muted-foreground">{p}</p>)}
                      <ul className="list-disc space-y-1.5 pl-5">
                        {b.maddeler.map((m) => <li key={m}>{m}</li>)}
                      </ul>
                    </AccordionContent>
                  </AccordionItem>
                ))}
              </Accordion>
            </BentoCard>
            <BentoCard id="sss" title="Sık sorulan sorular" Icon={CircleHelp} className="scroll-mt-24 sm:col-span-2 lg:col-span-3">
              <Accordion type="single" collapsible>
                {bilgi.sss.map((q) => (
                  <AccordionItem key={q.soru} value={q.soru}>
                    <AccordionTrigger>{q.soru}</AccordionTrigger>
                    <AccordionContent className="text-muted-foreground">{q.yanit}</AccordionContent>
                  </AccordionItem>
                ))}
              </Accordion>
              <p className="mt-auto pt-4 text-sm text-muted-foreground">Yanıtı bulamadın mı? Sağ alttaki asistana yaz.</p>
            </BentoCard>
          </BentoGrid>
        )}
      </main>
      <footer className="py-6 text-center text-sm text-muted-foreground">Dijital Staj Otomasyonu, ders projesi</footer>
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
    <div className="space-y-2 text-sm leading-relaxed">
      {satirlar.map((l, i) =>
        l.startsWith("- ") ? (
          <p key={i} className="rounded-xl bg-card/60 px-3 py-2">
            {l.includes(": ") ? <><strong className="font-semibold">{l.slice(2, l.indexOf(": "))}</strong>{okunur(l.slice(l.indexOf(": ")))}</> : okunur(l.slice(2))}
          </p>
        ) : (
          <p key={i} className="pt-1 font-medium">{okunur(l)}</p>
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
      <div className="space-y-6">
        {yillar.map((y) => {
          const gunler = liste.filter((t) => t.yil === y);
          return (
            <section key={y} aria-label={`${y} tatilleri`}>
              <h3 className="text-xl font-bold tracking-tight">
                {y}{gunler.some((t) => !t.kesin) && <span className="text-muted-foreground">*</span>}
              </h3>
              <ul className="mt-2 grid gap-x-8 text-sm sm:grid-cols-2 lg:grid-cols-4">
                {gunler.map((t) => (
                  <li key={t.tarih + t.ad} className="border-t py-2">
                    <p className="font-semibold tabular-nums">{t.tarih}{!t.kesin && "*"}</p>
                    <p>{t.ad}</p>
                    <p className="text-xs text-muted-foreground">{t.tur} tatil{t.yarim_gun && ", yarım gün"}</p>
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
      </div>
      {liste.some((t) => !t.kesin) && (
        <p className="mt-4 text-xs text-muted-foreground">
          * Dinî bayram tarihleri hesaplamaya dayanır; Diyanet o yılın takvimini yayımlayınca kesinleşir.
        </p>
      )}
    </>
  );
}
