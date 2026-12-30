"use client";

import { useEffect, useRef, useState } from "react";
import { MessageCircle, Send, X } from "lucide-react";
import { motion } from "motion/react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api, type ChatQuestion, type ChatReply } from "@/lib/api";

type Msg = { from: "ben" | "bot"; text: string; tur?: ChatReply["tur"] };

const TONE: Record<ChatReply["tur"], string> = {
  cevap: "bg-muted text-foreground",
  konu_disi: "bg-muted text-muted-foreground italic",
  bilinmiyor: "bg-amber-50 dark:bg-amber-950 text-amber-800 dark:text-amber-200",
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
      <Button onClick={() => setOpen(true)} aria-label="Staj asistanını aç" size="lg"
              className="fixed right-4 bottom-[max(1rem,env(safe-area-inset-bottom))] z-30 rounded-full shadow-lg shadow-primary/25 sm:right-5 sm:bottom-5">
        <MessageCircle aria-hidden /> Soru sor
      </Button>
    );

  return (
    <motion.section aria-label="Staj asistanı"
             initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} transition={{ duration: 0.18, ease: "easeOut" }}
             className="fixed inset-x-3 bottom-[max(0.75rem,env(safe-area-inset-bottom))] z-50 flex h-[75dvh] sm:inset-x-auto sm:right-5 sm:bottom-5 sm:h-[32rem] sm:max-h-[80vh] sm:w-[22rem] origin-bottom-right flex-col overflow-hidden rounded-2xl border bg-card shadow-xl shadow-primary/20">
      <header className="flex items-center justify-between bg-primary py-2 pl-5 pr-2 text-primary-foreground">
        <h2 className="font-semibold">Staj asistanı</h2>
        <Button variant="ghost" size="icon" onClick={() => setOpen(false)} aria-label="Kapat" className="hover:bg-white/15 hover:text-primary-foreground"><X /></Button>
      </header>

      <div className="flex-1 space-y-2 overflow-y-auto px-3 py-3 text-sm" aria-live="polite">
        {msgs.map((m, i) => (
          <p key={i} className={`max-w-[85%] whitespace-pre-line rounded-2xl px-3 py-2 ${
            m.from === "ben" ? "ml-auto bg-primary text-primary-foreground" : TONE[m.tur ?? "cevap"]}`}>
            {m.text}
          </p>
        ))}
        {busy && <p className="text-xs text-muted-foreground">Yanıt hazırlanıyor…</p>}
        {asked.length > 0 && (
          <details className="border-t border-border pt-3 text-xs">
            <summary className="cursor-pointer font-medium text-foreground">
              Sorduklarım ({asked.filter((q) => q.yanit).length}/{asked.length} yanıtlandı)
            </summary>
            <ul className="mt-2 space-y-2">
              {asked.map((q) => (
                <li key={q.id}>
                  <p className="text-muted-foreground">{q.soru}</p>
                  <p className={q.yanit ? "text-foreground" : "italic text-muted-foreground"}>{q.yanit ?? "Komisyon yanıtı bekleniyor"}</p>
                  {q.onaylandi_at && <p className="text-emerald-800 dark:text-emerald-200">Komisyon bu yanıtın doğru olduğunu onayladı</p>}
                </li>
              ))}
            </ul>
          </details>
        )}
        <div ref={end} />
      </div>

      <form onSubmit={send} className="flex gap-2 border-t border-border p-2">
        <label htmlFor="chat-soru" className="sr-only">Sorunuz</label>
        <Input id="chat-soru" value={soru} onChange={(e) => setSoru(e.target.value)} maxLength={500}
               placeholder="Sorunuzu yazın…" autoComplete="off" />
        <Button disabled={busy || !soru.trim()} size="icon" aria-label="Gönder"><Send /></Button>
      </form>
    </motion.section>
  );
}
