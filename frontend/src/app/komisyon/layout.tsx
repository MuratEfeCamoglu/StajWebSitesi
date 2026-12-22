import { Suspense } from "react";
import { Yukleniyor, Shell } from "@/components/Shell";

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense fallback={<Yukleniyor className="mx-auto w-full max-w-7xl px-4 py-24" />}>
      <Shell role="komisyon">{children}</Shell>
    </Suspense>
  );
}
