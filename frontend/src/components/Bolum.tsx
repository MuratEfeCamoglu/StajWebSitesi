import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

/** Sayfa bölümü: geniş ekranda başlık solda (kaydırınca görünür kalır), içerik sağda; dar ekranda alt alta. Kutu yok. */
export function Bolum({ id, baslik, aciklama, eylem, className, children }: {
  id?: string; baslik: ReactNode; aciklama?: ReactNode; eylem?: ReactNode; className?: string; children: ReactNode;
}) {
  return (
    <section id={id} className={cn("bolum-izgara scroll-mt-24", className)}>
      <div className="lg:sticky lg:top-24 lg:self-start">
        <h2 className="ara-baslik">{baslik}</h2>
        {aciklama && <p className="mt-2 max-w-prose text-sm text-muted-foreground">{aciklama}</p>}
        {eylem && <div className="mt-2 text-sm">{eylem}</div>}
      </div>
      <div className="min-w-0">{children}</div>
    </section>
  );
}
