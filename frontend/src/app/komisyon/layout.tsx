import { Suspense } from "react";
import { Shell } from "@/components/Shell";

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense fallback={<p className="p-10 text-center text-sm text-stone-500">Yükleniyor…</p>}>
      <Shell role="komisyon">{children}</Shell>
    </Suspense>
  );
}
