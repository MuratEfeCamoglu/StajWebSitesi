"use client";

import { useEffect, useState } from "react";
import { ErrorNote } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api, type Batch } from "@/lib/api";
import { trDate } from "@/lib/labels";

export default function Gonderimler() {
  const [batches, setBatches] = useState<Batch[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.batches().then(setBatches).catch((e) => setError(e.message));
  }, []);

  return (
    <div className="space-y-5">
      <h1 className="text-3xl font-extrabold tracking-tight">Staj bürosuna gönderimler</h1>
      <ErrorNote message={error} />
      {batches?.length === 0 && (
        <p className="text-sm text-muted-foreground">Henüz gönderim yok. Başvurular → “Büroya gönderilecek” sekmesinden seçip gönderin.</p>
      )}
      {batches && batches.length > 0 && (
        <div className="overflow-hidden rounded-2xl border border-border bg-card">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>#</TableHead>
                <TableHead>Tarih</TableHead>
                <TableHead>Alıcı</TableHead>
                <TableHead>Başvuru</TableHead>
                <TableHead>Teslim</TableHead>
                <TableHead />
              </TableRow>
            </TableHeader>
            <TableBody>
              {batches.map((b) => (
                <TableRow key={b.id}>
                  <TableCell className="tabular-nums">{b.id}</TableCell>
                  <TableCell>{trDate(b.created_at)}</TableCell>
                  <TableCell>{b.recipient}</TableCell>
                  <TableCell className="tabular-nums">{b.application_ids.length}</TableCell>
                  <TableCell className="text-muted-foreground">{b.delivery === "smtp" ? "E-posta (SMTP)" : "Dosyaya kaydedildi (.eml)"}</TableCell>
                  <TableCell className="text-right">
                    <Button variant="outline" onClick={() => api.downloadBatch(b.id).catch((e) => setError(e.message))}>
                      Excel’i indir
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
