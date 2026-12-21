"use client";

import { useCallback, useEffect, useState } from "react";
import { ErrorNote, btn, btnGhost, input } from "@/components/Shell";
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
  const [durum, setDurum] = useState<QuestionFilter>("acik");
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
    <div className="max-w-3xl space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Öğrenci soruları</h1>
        <div className="flex gap-2 text-sm" role="tablist">
          {TABS.map(([v, label]) => (
            <button key={v} role="tab" aria-selected={durum === v} onClick={() => { setItems(null); setDurum(v); }}
                    className={durum === v ? btn : btnGhost}>
              {label}
            </button>
          ))}
        </div>
      </div>
      <p className="text-sm text-slate-500">
        {INFO[durum]} &ldquo;Bilgi kaynağına ekle&rdquo; seçilirse chatbot benzer soruları bundan sonra bu yanıtla
        verir.
      </p>
      <input type="search" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Soru ya da yanıtta ara"
             aria-label="Sorularda ara" className={input} />
      <ErrorNote message={error} />
      {items?.length === 0 && <p className="text-sm text-slate-500">{q.trim() ? "Aramaya uyan soru yok." : "Soru yok."}</p>}
      <ul className="space-y-4">
        {items?.map((q) => <QuestionCard key={q.id} q={q} review={durum === "inceleme"} onDone={load} />)}
      </ul>
    </div>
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
    <li className="rounded-xl border border-slate-200 bg-white shadow-sm p-4">
      <p className="text-xs text-slate-500">
        {q.ogrenci?.ad_soyad} {q.ogrenci?.ogrenci_no && `· ${q.ogrenci.ogrenci_no}`} · {trDate(q.created_at)}
      </p>
      <p className="mt-1 font-medium">{q.soru}</p>
      {q.bot && (
        <p className="mt-1 text-xs text-slate-500">
          Chatbot yanıtladı{q.onaylandi_at && " · onaylandı ✓"}
        </p>
      )}
      <form onSubmit={(e) => { e.preventDefault(); run(() => api.answerQuestion(q.id, yanit.trim(), sss)); }}
            className="mt-3 space-y-2">
        <label htmlFor={`yanit-${q.id}`} className="sr-only">Yanıt</label>
        <textarea id={`yanit-${q.id}`} value={yanit} onChange={(e) => setYanit(e.target.value)} rows={3}
                  maxLength={2000} required className={input} placeholder="Yanıtınız" />
        <div className="flex items-center justify-between gap-3">
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input type="checkbox" checked={sss} onChange={(e) => setSss(e.target.checked)} />
            Chatbot bilgi kaynağına ekle
          </label>
          <div className="flex gap-2">
            {review && (
              <button type="button" disabled={busy} onClick={() => run(() => api.approveBotAnswer(q.id))} className={btn}>
                Doğru, onayla
              </button>
            )}
            <button disabled={busy || !yanit.trim() || (review && yanit.trim() === q.yanit)}
                    className={review ? btnGhost : btn}>
              {q.yanit ? "Düzelt ve bildir" : "Yanıtla ve bildir"}
            </button>
          </div>
        </div>
        <ErrorNote message={error} />
      </form>
    </li>
  );
}
