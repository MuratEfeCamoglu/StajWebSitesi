"use client";

import { useEffect, useRef, useState } from "react";
import { ErrorNote } from "@/components/Shell";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

/**
 * PDF'i sayfa içindeki pencerede açar. Yeni sekme dosya indikten sonra istenirse tarayıcı engelliyor;
 * bu yüzden "Yeni sekmede aç" ancak belge hazır olunca, gerçek bir bağlantı olarak görünür.
 */
export function BelgeAc({ appId, docId, ad, baslik, children, ...props }: {
  appId: number; docId: number; ad: string; baslik: string;
} & Pick<React.ComponentProps<typeof Button>, "children" | "variant" | "className">) {
  const [acik, setAcik] = useState(false);
  return (
    <>
      <Button {...props} aria-haspopup="dialog" onClick={() => setAcik(true)}>{children}</Button>
      {acik && <Pencere appId={appId} docId={docId} ad={ad} baslik={baslik} onClose={() => setAcik(false)} />}
    </>
  );
}

function Pencere({ appId, docId, ad, baslik, onClose }: {
  appId: number; docId: number; ad: string; baslik: string; onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [url, setUrl] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => { ref.current?.showModal(); }, []);

  useEffect(() => {
    let alive = true;
    let made: string | null = null;
    api.documentUrl(appId, docId)
      .then((u) => { if (alive) { made = u; setUrl(u); } else URL.revokeObjectURL(u); })
      .catch((e) => alive && setError(e.message));
    return () => { alive = false; if (made) URL.revokeObjectURL(made); };
  }, [appId, docId]);

  return (
    <dialog ref={ref} onClose={onClose} aria-label={baslik}
            className="m-auto h-[92dvh] w-[min(64rem,96vw)] max-w-none rounded-lg bg-background p-0 text-foreground backdrop:bg-black/50">
      <div className="flex h-full flex-col">
        <div className="flex flex-wrap items-center justify-between gap-x-5 gap-y-2 px-4 py-3">
          <p className="font-medium">{baslik}</p>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
            {url && (
              <>
                <a href={url} target="_blank" rel="noreferrer" className="font-medium text-primary underline-offset-4 hover:underline">Yeni sekmede aç</a>
                <a href={url} download={ad} className="font-medium text-primary underline-offset-4 hover:underline">İndir</a>
              </>
            )}
            <Button variant="outline" onClick={() => ref.current?.close()}>Kapat</Button>
          </div>
        </div>
        {error ? <div className="px-4"><ErrorNote message={error} /></div>
          : url ? <iframe title={baslik} src={url} className="w-full flex-1 bg-muted" />
          : <p role="status" className="px-4 py-6 text-muted-foreground">Belge açılıyor…</p>}
      </div>
    </dialog>
  );
}
