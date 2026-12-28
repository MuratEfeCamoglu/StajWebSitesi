"use client";

import { useCallback, useEffect, useState } from "react";
import { ErrorNote } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { api, type ChatQuestion, type QuestionFilter } from "@/lib/api";
import { trDate } from "@/lib/labels";

const TABS: [QuestionFilter, string][] = [["acik", "Yanıt bekleyen"], ["inceleme", "Chatbot yanıtları"], ["yanitlanan", "Yanıtlanan"]];
const INFO: Record<QuestionFilter, string> = {
  acik: "Chatbot'un yanıtlayamadığı sorular. Yanıtınız öğrenciye bildirim olarak gider.",
  inceleme: "Chatbot'un kendi verdiği, henüz incelenmemiş yanıtlar. Doğruysa onaylayın (öğrenciye \"size verilen yanıt doğrudur\" bildirimi gider); yanlışsa düzeltin.",
  yanitlanan: "Yanıtladığınız, onayladığınız ya da düzelttiğiniz sorular.",
};

/** Öğrenci soruları (Adım 8): yanıtlanamayanları yanıtla, chatbot yanıtlarını onayla/düzelt; öğrenciye bildirim gider. */
export default function Sorular() {
  const [durum, setDurum] = useState<QuestionFilter>(() =>
    new URLSearchParams(window.location.search).get("sekme") === "inceleme" ? "inceleme" : "acik");
  const [items, setItems] = useState<ChatQuestion[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [q, setQ] = useState("");

  const load = useCallback(() => {
    api.chatQuestions(durum, q.trim() || undefined)
      .then((r) => { setItems(r); setError(null); }).catch((e) => setError(e.message));
  }, [durum, q]);
  useEffect(() => {
    const t = setTimeout(load, 250);
    return () => clearTimeout(t);
  }, [load]);

  return (
    <Tabs value={durum} onValueChange={(v) => { setItems(null); setDurum(v as QuestionFilter); }} className="gap-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="baslik">Öğrenci soruları</h1>
        <TabsList variant="line" className="flex-wrap justify-start gap-x-6 p-0 group-data-horizontal/tabs:h-auto">
          {TABS.map(([v, label]) => <TabsTrigger key={v} value={v} className="flex-none px-0 py-1.5 text-base after:bg-primary group-data-horizontal/tabs:after:bottom-0">{label}</TabsTrigger>)}
        </TabsList>
      </div>
      <TabsContent value={durum} className="space-y-6">
      <p className="max-w-prose text-base text-muted-foreground">
        {INFO[durum]} &ldquo;Bilgi kaynağına ekle&rdquo; seçilirse chatbot benzer soruları bundan sonra bu yanıtla
        verir.
      </p>
      <Input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Soru ya da yanıtta ara"
             aria-label="Sorularda ara" className="max-w-md" />
      <ErrorNote message={error} />
      {items?.length === 0 && <p className="text-sm text-muted-foreground">{q.trim() ? "Aramaya uyan soru yok." : "Soru yok."}</p>}
      <ul className="divide-y">
        {items?.map((q) => <QuestionCard key={q.id} q={q} review={durum === "inceleme"} onDone={load} />)}
      </ul>
      </TabsContent>
    </Tabs>
  );
}

function QuestionCard({ q, review, onDone }: { q: ChatQuestion; review: boolean; onDone: () => void }) {
  const [yanit, setYanit] = useState(q.yanit ?? "");
  const [sss, setSss] = useState(q.sss);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await action();
      onDone();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="grid gap-x-[clamp(2rem,5vw,6rem)] gap-y-4 py-8 first:pt-2 lg:grid-cols-2">
      <div>
      <p className="text-sm text-muted-foreground">
        {q.ogrenci?.ad_soyad} {q.ogrenci?.ogrenci_no && `(${q.ogrenci.ogrenci_no})`}, {trDate(q.created_at)}
      </p>
      <p className="mt-1 max-w-prose text-xl leading-snug font-semibold">{q.soru}</p>
      {q.bot && (
        <p className="mt-1 text-sm text-muted-foreground">
          Chatbot yanıtladı{q.onaylandi_at && ", onaylandı"}
        </p>
      )}
      </div>
      <form onSubmit={(e) => { e.preventDefault(); run(() => api.answerQuestion(q.id, yanit.trim(), sss)); }}
            className="space-y-3">
        <label htmlFor={`yanit-${q.id}`} className="sr-only">Yanıt</label>
        <Textarea id={`yanit-${q.id}`} value={yanit} onChange={(e) => setYanit(e.target.value)} rows={3}
                  maxLength={2000} required placeholder="Yanıtınız" />
        <div className="flex flex-wrap items-center justify-between gap-3">
          <label className="flex items-center gap-2 text-sm text-foreground">
            <input type="checkbox" checked={sss} onChange={(e) => setSss(e.target.checked)} />
            Chatbot bilgi kaynağına ekle
          </label>
          <div className="flex flex-wrap gap-2">
            {review && (
              <Button type="button" disabled={busy} onClick={() => run(() => api.approveBotAnswer(q.id))}>
                Doğru, onayla
              </Button>
            )}
            <Button variant={review ? "outline" : "default"} disabled={busy || !yanit.trim() || (review && yanit.trim() === q.yanit)}>
              {q.yanit ? "Düzelt ve bildir" : "Yanıtla ve bildir"}
            </Button>
          </div>
        </div>
        <ErrorNote message={error} />
      </form>
    </li>
  );
}
