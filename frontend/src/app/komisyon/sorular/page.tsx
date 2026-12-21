"use client";

import { useCallback, useEffect, useState } from "react";
import { ErrorNote, btn, btnGhost, input } from "@/components/Shell";
import { api, type ChatQuestion } from "@/lib/api";
import { trDate } from "@/lib/labels";

/** Chatbot'un yanıtlayamadığı sorular (Adım 8): komisyon yanıtlar/düzeltir, öğrenciye bildirim gider. */
export default function Sorular() {
  const [acik, setAcik] = useState(true);
  const [items, setItems] = useState<ChatQuestion[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    api.chatQuestions(acik).then((r) => { setItems(r); setError(null); }).catch((e) => setError(e.message));
  }, [acik]);
  useEffect(load, [load]);

  return (
    <div className="max-w-3xl space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold tracking-tight">Öğrenci soruları</h1>
        <div className="flex gap-2 text-sm" role="tablist">
          {[true, false].map((v) => (
            <button key={String(v)} role="tab" aria-selected={acik === v} onClick={() => setAcik(v)}
                    className={acik === v ? btn : btnGhost}>
              {v ? "Yanıt bekleyen" : "Yanıtlanan"}
            </button>
          ))}
        </div>
      </div>
      <p className="text-sm text-stone-500">
        Chatbot&apos;un yanıtlayamadığı sorular. Yanıtınız öğrenciye bildirim olarak gider; &ldquo;bilgi kaynağına
        ekle&rdquo; seçilirse chatbot benzer soruları bundan sonra kendisi yanıtlar.
      </p>
      <ErrorNote message={error} />
      {items?.length === 0 && <p className="text-sm text-stone-500">Soru yok.</p>}
      <ul className="space-y-4">
        {items?.map((q) => <QuestionCard key={q.id} q={q} onDone={load} />)}
      </ul>
    </div>
  );
}

function QuestionCard({ q, onDone }: { q: ChatQuestion; onDone: () => void }) {
  const [yanit, setYanit] = useState(q.yanit ?? "");
  const [sss, setSss] = useState(q.sss);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api.answerQuestion(q.id, yanit.trim(), sss);
      onDone();
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="rounded-lg border border-stone-200 bg-white p-4">
      <p className="text-xs text-stone-500">
        {q.ogrenci?.ad_soyad} {q.ogrenci?.ogrenci_no && `· ${q.ogrenci.ogrenci_no}`} · {trDate(q.created_at)}
      </p>
      <p className="mt-1 font-medium">{q.soru}</p>
      <form onSubmit={save} className="mt-3 space-y-2">
        <label htmlFor={`yanit-${q.id}`} className="sr-only">Yanıt</label>
        <textarea id={`yanit-${q.id}`} value={yanit} onChange={(e) => setYanit(e.target.value)} rows={3}
                  maxLength={2000} required className={input} placeholder="Yanıtınız" />
        <div className="flex items-center justify-between gap-3">
          <label className="flex items-center gap-2 text-sm text-stone-700">
            <input type="checkbox" checked={sss} onChange={(e) => setSss(e.target.checked)} />
            Chatbot bilgi kaynağına ekle
          </label>
          <button disabled={busy || !yanit.trim()} className={btn}>{q.yanit ? "Düzelt ve bildir" : "Yanıtla ve bildir"}</button>
        </div>
        <ErrorNote message={error} />
      </form>
    </li>
  );
}
