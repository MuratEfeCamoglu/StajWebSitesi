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
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight">Tamamlanan stajlar</h1>
          <p className="text-sm text-muted-foreground">Komisyonun aktardığı öğrenciler. Notları OBS&apos;ye bu listeden girin.</p>
        </div>
        <Button disabled={!shown.length} onClick={() => api.downloadTransfers(donem || undefined).catch((e) => setError(e.message))}>
          <Download aria-hidden /> Excel indir
        </Button>
      </div>

      <div className="flex flex-wrap gap-3">
        <label className="text-sm">
          <span className="mb-1 block text-muted-foreground">Dönem</span>
          <NativeSelect value={donem} onChange={(e) => setDonem(e.target.value)} className="w-40">
            <option value="">Tümü</option>
            {donemler.map((d) => <option key={d} value={d}>{d}</option>)}
          </NativeSelect>
        </label>
        <label className="text-sm">
          <span className="mb-1 block text-muted-foreground">Ara</span>
          <Input value={q} onChange={(e) => setQ(e.target.value)} className="w-64" placeholder="Ad soyad veya öğrenci no" />
        </label>
      </div>

      <ErrorNote message={error} />

      {rows === null ? (
        <p className="text-sm text-muted-foreground">Yükleniyor…</p>
      ) : shown.length === 0 ? (
        <p className="text-sm text-muted-foreground">Listede öğrenci yok.</p>
      ) : (
        <div className="overflow-hidden rounded-2xl border border-border bg-card">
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
                  <TableCell className="tabular-nums">{r.ogrenci_no}</TableCell>
                  <TableCell className="font-medium">{r.ad_soyad}</TableCell>
                  <TableCell>{r.donem}</TableCell>
                  <TableCell>{r.firma}</TableCell>
                  <TableCell className="tabular-nums">{r.baslama}</TableCell>
                  <TableCell className="tabular-nums">{r.bitis}</TableCell>
                  <TableCell className="text-muted-foreground">{trDate(r.created_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
