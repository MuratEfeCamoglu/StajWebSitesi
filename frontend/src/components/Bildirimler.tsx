"use client";

import { useCallback, useEffect, useState } from "react";
import { ErrorNote } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api, type Channel, type NotificationItem, type NotifySettings } from "@/lib/api";
import { trDate } from "@/lib/labels";

const DELIVERY: Record<NotificationItem["delivery"], { label: string; cls: string }> = {
  bekliyor: { label: "Gönderiliyor", cls: "bg-muted text-foreground" },
  smtp: { label: "E-posta gönderildi", cls: "bg-emerald-50 text-emerald-800" },
  telegram: { label: "Telegram'a gönderildi", cls: "bg-emerald-50 text-emerald-800" },
  dosya: { label: "Dosyaya yazıldı (demo)", cls: "bg-sky-50 text-sky-800" },
  hata: { label: "Gönderilemedi", cls: "bg-rose-50 text-rose-800" },
  sistem: { label: "Yalnız sistem içi", cls: "bg-muted text-foreground" },
};

export function Bildirimler() {
  const [settings, setSettings] = useState<NotifySettings | null>(null);
  const [channel, setChannel] = useState<Channel>("eposta");
  const [chatId, setChatId] = useState("");
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [unread, setUnread] = useState<Set<number>>(new Set());
  const loadList = useCallback(() => api.notifications().then((ns) => {
    setItems(ns);
    // Sayfa açılınca okundu sayılır; bu ziyarette yeni olanlar vurgulu kalır.
    const fresh = ns.filter((n) => !n.read_at).map((n) => n.id);
    if (fresh.length) {
      setUnread((u) => new Set([...u, ...fresh]));
      api.markRead(fresh).then(() => window.dispatchEvent(new Event("bildirim-okundu"))).catch(() => {});
    }
  }).catch((e) => setError(e.message)), []);
  useEffect(() => {
    api.notifySettings()
      .then((s) => { setSettings(s); setChannel(s.channel); setChatId(s.telegram_chat_id ?? ""); })
      .catch((e) => setError(e.message));
    loadList();
  }, [loadList]);

  async function act(fn: () => Promise<string>) {
    setBusy(true);
    setError(null);
    setInfo(null);
    try {
      setInfo(await fn());
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  const save = (e: React.FormEvent) => {
    e.preventDefault();
    act(async () => {
      const s = await api.saveNotifySettings(channel, chatId.trim());
      setSettings(s);
      return "Kaydedildi.";
    });
  };

  const test = () => act(async () => {
    const n = await api.testNotification();
    await loadList();
    if (n.delivery === "hata") throw new Error(`Deneme mesajı gönderilemedi: ${n.error}`);
    return `Deneme mesajı: ${DELIVERY[n.delivery].label.toLowerCase()}.`;
  });

  const dirty = settings !== null && (channel !== settings.channel || chatId.trim() !== (settings.telegram_chat_id ?? ""));

  return (
    <div className="grid items-start gap-4 lg:grid-cols-[1fr_1.6fr]">
      <div className="mb-2 max-w-3xl lg:col-span-2">
        <h1 className="text-3xl font-extrabold tracking-tight">Bildirimler</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Sistem içi bildirim merkezi. Süreçteki her değişiklik (başvuru gönderildi, ön denetim sonucu, komisyon kararı,
          büroya gönderim, okul onayı, defter, tamamlanma, chatbot yanıtı) burada listelenir ve seçtiğiniz kanaldan da gönderilir.
        </p>
      </div>

      <form onSubmit={save} className="space-y-4 rounded-3xl border bg-card p-5">
        <fieldset className="space-y-2" disabled={!settings}>
          <legend className="mb-1 text-sm font-medium text-foreground">Kanal</legend>
          <label className="flex items-center gap-2 text-sm">
            <input type="radio" name="kanal" checked={channel === "eposta"} onChange={() => setChannel("eposta")} />
            E-posta <span className="text-muted-foreground">({settings?.email ?? "…"})</span>
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input type="radio" name="kanal" checked={channel === "telegram"} onChange={() => setChannel("telegram")} />
            Telegram
          </label>
        </fieldset>

        {channel === "telegram" && (
          <div className="space-y-2">
            <label className="block text-sm">
              <span className="mb-1 block font-medium text-foreground">Telegram sohbet kimliği (chat id)</span>
              <Input inputMode="numeric" value={chatId} onChange={(e) => setChatId(e.target.value)}
                     placeholder="123456789" required />
            </label>
            <ol className="list-decimal space-y-0.5 pl-5 text-xs text-muted-foreground">
              <li>Telegram&apos;da staj botunu açıp <code>/start</code> yazın (bot size ancak bundan sonra yazabilir).</li>
              <li>Kimliğinizi öğrenmek için <code>@userinfobot</code>&apos;a yazın; verdiği <b>Id</b> numarasını buraya girin.</li>
            </ol>
            {settings && !settings.telegram_bot_ready && (
              <p className="text-xs text-amber-800">
                Sunucuda bot tanımlı değil: mesajlar şimdilik gönderilmez, test için dosyaya yazılır.
              </p>
            )}
          </div>
        )}

        <ErrorNote message={error} />
        {info && <p role="status" className="text-sm text-emerald-700">{info}</p>}
        <div className="flex flex-wrap gap-2">
          <Button disabled={busy || !dirty}>Kaydet</Button>
          <Button variant="outline" type="button" disabled={busy || dirty || !settings} onClick={test}
                  title={dirty ? "Önce kaydedin" : undefined}>
            Deneme mesajı gönder
          </Button>
        </div>
      </form>

      <section aria-labelledby="gecmis" className="space-y-3 rounded-3xl border bg-card p-5">
        <h2 id="gecmis" className="font-semibold">Gelen bildirimler</h2>
        {items.length === 0 ? (
          <p className="text-sm text-muted-foreground">Henüz bildirim yok.</p>
        ) : (
          <ul className="space-y-2">
            {items.map((n) => (
              <li key={n.id} className={`rounded-xl p-4 ${unread.has(n.id) ? "bg-nusha-sari" : "bg-muted"}`}>
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <p className="font-medium text-foreground">
                    {unread.has(n.id) && <span className="mr-2 rounded bg-rose-600 px-1.5 py-0.5 text-xs text-white">Yeni</span>}
                    {n.subject}
                  </p>
                  <span className="text-xs text-muted-foreground">{trDate(n.created_at)}</span>
                </div>
                <p className="mt-1 whitespace-pre-line text-sm text-foreground">{n.body}</p>
                <p className="mt-2 flex flex-wrap items-center gap-2 text-xs">
                  <span className={`rounded px-1.5 py-0.5 ${DELIVERY[n.delivery].cls}`}>{DELIVERY[n.delivery].label}</span>
                  {n.delivery !== "sistem" && <span className="text-muted-foreground">{n.channel === "telegram" ? "Telegram" : "E-posta"}</span>}
                  {n.error && <span className="text-rose-700">{n.error}</span>}
                </p>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
