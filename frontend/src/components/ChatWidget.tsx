"use client";

import { useEffect, useRef, useState } from "react";
import { api, type ChatQuestion, type ChatReply } from "@/lib/api";

type Msg = { from: "ben" | "bot"; text: string; tur?: ChatReply["tur"] };

const TONE: Record<ChatReply["tur"], string> = {
  cevap: "bg-slate-100 text-slate-900",
  konu_disi: "bg-slate-100 text-slate-500 italic",
  bilinmiyor: "bg-amber-50 text-amber-900 ring-1 ring-amber-200",
};

/** Sağ alt köşe staj asistanı (Adım 8). Bilinmeyen soru komisyona iletilir; yanıtı "Komisyona sorduklarım"da görünür. */
/** herkese=true: girişsiz ziyaretçi; hiçbir şey kaydedilmez, bilinmeyen soru için giriş önerilir. */
export function ChatWidget({ herkese = false }: { herkese?: boolean }) {
  const [open, setOpen] = useState(false);
  const [msgs, setMsgs] = useState<Msg[]>([
    { from: "bot", text: "Merhaba! Staj süreciyle ilgili sorularınızı yanıtlarım (ör. “Staj kaç iş günü?”).", tur: "cevap" },
  ]);
  const [soru, setSoru] = useState("");
  const [busy, setBusy] = useState(false);
  const [asked, setAsked] = useState<ChatQuestion[]>([]);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (open && !herkese) api.myQuestions().then(setAsked).catch(() => {});
  }, [open, herkese]);
  // Yeni Chromium'da scrollIntoView Promise döner; effect'ten dönerse React çöker.
  useEffect(() => { end.current?.scrollIntoView({ block: "end" }); }, [msgs, busy]);

  async function send(e: React.FormEvent) {
    e.preventDefault();
    const q = soru.trim();
    if (!q || busy) return;
    setSoru("");
    setMsgs((m) => [...m, { from: "ben", text: q }]);
    setBusy(true);
    try {
      const r = await (herkese ? api.askPublic(q) : api.ask(q));
      setMsgs((m) => [...m, { from: "bot", text: r.yanit, tur: r.tur }]);
      if (!herkese && r.tur !== "konu_disi") setAsked(await api.myQuestions());
    } catch (err) {
      setMsgs((m) => [...m, { from: "bot", text: (err as Error).message, tur: "bilinmiyor" }]);
    } finally {
      setBusy(false);
    }
  }

  if (!open)
    return (
      <button onClick={() => setOpen(true)} aria-label="Staj asistanını aç"
              className="fixed bottom-5 right-5 rounded-full bg-brand-700 px-5 py-3 text-sm font-medium text-white shadow-lg shadow-brand-900/30 transition hover:-translate-y-0.5 hover:bg-brand-800 active:scale-95">
        Soru sor
      </button>
    );

  return (
    <section aria-label="Staj asistanı"
             className="belir fixed bottom-5 right-5 flex h-[32rem] max-h-[80vh] w-[22rem] max-w-[calc(100vw-2.5rem)] flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xl">
      <header className="flex items-center justify-between border-b border-slate-200 px-4 py-2.5">
        <h2 className="text-sm font-semibold">Staj asistanı</h2>
        <button onClick={() => setOpen(false)} aria-label="Kapat" className="text-slate-500 hover:text-slate-900">✕</button>
      </header>

      <div className="flex-1 space-y-2 overflow-y-auto px-3 py-3 text-sm" aria-live="polite">
        {msgs.map((m, i) => (
          <p key={i} className={`max-w-[85%] whitespace-pre-line rounded-lg px-3 py-2 ${
            m.from === "ben" ? "ml-auto bg-brand-700 text-white" : TONE[m.tur ?? "cevap"]}`}>
            {m.text}
          </p>
        ))}
        {busy && <p className="text-xs text-slate-400">Yanıt hazırlanıyor…</p>}
        {asked.length > 0 && (
          <details className="rounded-lg border border-slate-200 px-3 py-2 text-xs">
            <summary className="cursor-pointer font-medium text-slate-700">
              Sorduklarım ({asked.filter((q) => q.yanit).length}/{asked.length} yanıtlandı)
            </summary>
            <ul className="mt-2 space-y-2">
              {asked.map((q) => (
                <li key={q.id}>
                  <p className="text-slate-500">{q.soru}</p>
                  <p className={q.yanit ? "text-slate-900" : "italic text-slate-400"}>{q.yanit ?? "Komisyon yanıtı bekleniyor"}</p>
                  {q.onaylandi_at && <p className="text-emerald-700">✓ Komisyon bu yanıtın doğru olduğunu onayladı</p>}
                </li>
              ))}
            </ul>
          </details>
        )}
        <div ref={end} />
      </div>

      <form onSubmit={send} className="flex gap-2 border-t border-slate-200 p-2">
        <label htmlFor="chat-soru" className="sr-only">Sorunuz</label>
        <input id="chat-soru" value={soru} onChange={(e) => setSoru(e.target.value)} maxLength={500}
               placeholder="Sorunuzu yazın…" autoComplete="off"
               className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none focus:ring-1 focus:ring-brand-600" />
        <button disabled={busy || !soru.trim()}
                className="rounded-md bg-brand-700 px-3 py-2 text-sm font-medium text-white hover:bg-brand-800 disabled:opacity-50">
          Gönder
        </button>
      </form>
    </section>
  );
}
