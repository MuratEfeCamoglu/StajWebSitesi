"use client";

import { useLayoutEffect } from "react";
import { Moon, Sun } from "lucide-react";
import { Button } from "@/components/ui/button";
import { kayitliTemayiUygula, temaDegistir } from "@/lib/tema";

/** Açık/koyu tema. Simgeyi CSS seçer: sunucu temayı bilmediği için React durumu tutulmaz. */
export function TemaDugmesi({ className }: { className?: string }) {
  // Adres çubuğu rengi + geliştirmede React'in html sınıfını sıfırlaması için.
  useLayoutEffect(kayitliTemayiUygula, []);
  return (
    <Button variant="ghost" size="icon" type="button" onClick={temaDegistir} className={className}
            aria-label="Açık/koyu tema değiştir" title="Açık/koyu tema değiştir">
      <Sun className="hidden dark:block" aria-hidden />
      <Moon className="dark:hidden" aria-hidden />
    </Button>
  );
}
