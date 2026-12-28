import { Suspense } from "react";
import { Yukleniyor, Shell } from "@/components/Shell";

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense fallback={<Yukleniyor className="kap py-24" />}>
      <Shell role="komisyon">{children}</Shell>
    </Suspense>
  );
}
