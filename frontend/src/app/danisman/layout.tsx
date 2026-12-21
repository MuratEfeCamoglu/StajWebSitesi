import { Suspense } from "react";
import { Shell } from "@/components/Shell";

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense fallback={<p className="p-10 text-center text-sm text-slate-500">Yükleniyor…</p>}>
      <Shell role="danisman">{children}</Shell>
    </Suspense>
  );
}
