"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { BackLink, ErrorNote, useUser } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { api } from "@/lib/api";
import { demoBasvuru } from "@/lib/demo";
import { donemSecenekleri } from "@/lib/labels";

/** Staj başvurusu (gereksinim §3.3): giriş yapan öğrenciden ayrıca kimlik istenmez. */
export default function YeniBasvuru() {
  const router = useRouter();
  const user = useUser();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const donemler = donemSecenekleri();
  const demo = demoBasvuru(user?.email);

  async function gonder(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      const a = await api.create({
        donem: String(f.get("donem")), ucretli: f.get("ucretli") === "evet", firma_adi: String(f.get("firma")),
        baslama_tarihi: String(f.get("baslama")), bitis_tarihi: String(f.get("bitis")),
      });
      router.push(`/basvurular/${a.id}/form`);
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  return (
    <div className="max-w-2xl space-y-[clamp(1.75rem,4vw,3rem)]">
      <div>
        <BackLink href="/basvurular">Staj bilgileri</BackLink>
        <h1 className="mt-2 baslik">Staj başvurusu</h1>
      </div>

      <form onSubmit={gonder} className="space-y-5">
        <p className="text-sm text-foreground">{user?.ad_soyad}, {user?.ogrenci_no}</p>
        {demo && <p className="text-sm text-muted-foreground">Demo hesabı: bu ve sonraki formdaki alanlar sahte verilerle dolu gelir.</p>}
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="text-sm">
            <span className="mb-1 block font-medium text-foreground">Akademik yıl</span>
            <NativeSelect className="w-full" name="donem" defaultValue={demo && donemler.includes(demo.donem) ? demo.donem : donemler[0]}>
              {donemler.map((d) => <option key={d}>{d}</option>)}
            </NativeSelect>
          </label>
          <fieldset className="text-sm">
            <legend className="mb-1 font-medium text-foreground">Firma ücret ödeyecek mi?</legend>
            <div className="flex gap-4 py-2">
              <label className="flex items-center gap-1.5"><input type="radio" name="ucretli" value="hayir" defaultChecked={!demo} /> Hayır</label>
              <label className="flex items-center gap-1.5"><input type="radio" name="ucretli" value="evet" defaultChecked={!!demo} /> Evet</label>
            </div>
          </fieldset>
          <label className="text-sm sm:col-span-2">
            <span className="mb-1 block font-medium text-foreground">Firma adı</span>
            <Input name="firma" required minLength={2} maxLength={200} defaultValue={demo?.firma} />
          </label>
          <label className="text-sm">
            <span className="mb-1 block font-medium text-foreground">Başlama tarihi</span>
            <Input name="baslama" type="date" required defaultValue={demo?.baslama} />
          </label>
          <label className="text-sm">
            <span className="mb-1 block font-medium text-foreground">Bitiş tarihi</span>
            <Input name="bitis" type="date" required defaultValue={demo?.bitis} />
          </label>
        </div>
        <p className="text-sm text-muted-foreground">
          Staj en az 20 iş günü olmalı ve akademik takvimdeki yaz dönemine sığmalı. Sonraki adımda EK-1&apos;i,
          ücretli stajda EK-2 ve Excel tablosunu da sitede doldurursunuz; imza ve kaşe için PDF&apos;i indirirsiniz.
        </p>
        <ErrorNote message={error} />
        <Button disabled={busy}>{busy ? "Gönderiliyor…" : "Başvuruyu oluştur"}</Button>
      </form>
    </div>
  );
}
