"use client";

import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { ErrorNote } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { NativeSelect } from "@/components/ui/native-select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api, type Transfer } from "@/lib/api";
import { donemSecenekleri, trDate } from "@/lib/labels";

/** Komisyonun "Aktar" ettiği tamamlanan stajlar: danışmanlar OBS'ye notu buradan girer. */
export default function DanismanPage() {
  const [donem, setDonem] = useState("");
  const [rows, setRows] = useState<Transfer[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [q, setQ] = useState("");

  useEffect(() => {
    api.transfers().then(setRows).catch((e) => setError(e.message));
  }, []);

  const donemler = [...new Set([...(rows ?? []).map((r) => r.donem), ...donemSecenekleri()])].sort().reverse();
  const needle = q.trim().toLocaleLowerCase("tr");
  const shown = (rows ?? []).filter((r) => (!donem || r.donem === donem)
    && (!needle || r.ad_soyad.toLocaleLowerCase("tr").includes(needle) || r.ogrenci_no.includes(needle)));

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="baslik">Tamamlanan stajlar</h1>
          <p className="mt-2 text-muted-foreground">Komisyonun aktardığı öğrenciler. Notları OBS&apos;ye bu listeden girin.</p>
        </div>
        <Button disabled={!shown.length} onClick={() => api.downloadTransfers(donem || undefined).catch((e) => setError(e.message))}>
          <Download aria-hidden /> Excel indir
        </Button>
      </div>

      <div className="flex flex-wrap gap-4">
        <label className="w-full text-sm sm:w-40">
          <span className="mb-1 block text-muted-foreground">Dönem</span>
          <NativeSelect value={donem} onChange={(e) => setDonem(e.target.value)} className="w-full">
            <option value="">Tümü</option>
            {donemler.map((d) => <option key={d} value={d}>{d}</option>)}
          </NativeSelect>
        </label>
        <label className="w-full text-sm sm:w-72">
          <span className="mb-1 block text-muted-foreground">Ara</span>
          <Input value={q} onChange={(e) => setQ(e.target.value)} className="w-full" placeholder="Ad soyad veya öğrenci no" />
        </label>
      </div>

      <ErrorNote message={error} />

      {rows === null ? (
        <p className="text-sm text-muted-foreground">Yükleniyor…</p>
      ) : shown.length === 0 ? (
        <p className="text-sm text-muted-foreground">Listede öğrenci yok.</p>
      ) : (
        <div>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Öğrenci No</TableHead>
                <TableHead>Ad Soyad</TableHead>
                <TableHead>Dönem</TableHead>
                <TableHead>Firma</TableHead>
                <TableHead>Başlama</TableHead>
                <TableHead>Bitiş</TableHead>
                <TableHead>Aktarım</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {shown.map((r) => (
                <TableRow key={r.application_id}>
                  <TableCell etiket="Öğrenci No" className="tabular-nums">{r.ogrenci_no}</TableCell>
                  <TableCell etiket="Ad Soyad" className="font-medium">{r.ad_soyad}</TableCell>
                  <TableCell etiket="Dönem">{r.donem}</TableCell>
                  <TableCell etiket="Firma" className="whitespace-normal">{r.firma}</TableCell>
                  <TableCell etiket="Başlama" className="tabular-nums">{r.baslama}</TableCell>
                  <TableCell etiket="Bitiş" className="tabular-nums">{r.bitis}</TableCell>
                  <TableCell etiket="Aktarım" className="text-muted-foreground">{trDate(r.created_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
