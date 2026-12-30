"use client";

import { Bar, BarChart, LabelList, XAxis, YAxis } from "recharts";
import { ChartContainer, ChartTooltip, ChartTooltipContent } from "@/components/ui/chart";
import type { AppStatus } from "@/lib/api";
import { STATUS } from "@/lib/labels";

/** Başvuruların durumlara dağılımı, süreç sırasıyla. Ekran okuyucu için aynı veri liste olarak da var. */
export function DurumGrafigi({ durumlar }: { durumlar: Record<AppStatus, number> }) {
  // Aynı adı taşıyan durumlar (eski ön denetim kayıtları) tek çubukta toplanır.
  const toplam = new Map<string, number>();
  for (const s of Object.keys(STATUS) as AppStatus[]) {
    toplam.set(STATUS[s].label, (toplam.get(STATUS[s].label) ?? 0) + (durumlar[s] ?? 0));
  }
  const data = [...toplam].map(([ad, sayi]) => ({ ad, sayi }));

  return (
    <>
      <div aria-hidden>
        <ChartContainer config={{ sayi: { label: "Başvuru", color: "var(--chart-1)" } }} className="aspect-auto w-full"
                        style={{ height: data.length * 30 }}>
          <BarChart data={data} layout="vertical" margin={{ left: 0, right: 32, top: 0, bottom: 0 }} accessibilityLayer={false}>
            <XAxis type="number" hide domain={[0, "dataMax"]} />
            <YAxis type="category" dataKey="ad" width={150} tickLine={false} axisLine={false} interval={0} tick={{ fontSize: 13, fill: "var(--muted-foreground)" }} />
            <ChartTooltip cursor={{ fill: "var(--muted)" }} content={<ChartTooltipContent />} />
            <Bar dataKey="sayi" fill="var(--color-sayi)" radius={[0, 4, 4, 0]} maxBarSize={18} isAnimationActive={false}>
              <LabelList dataKey="sayi" position="right" className="fill-foreground font-semibold" fontSize={13} />
            </Bar>
          </BarChart>
        </ChartContainer>
      </div>
      <ul className="sr-only">
        {data.map((d) => <li key={d.ad}>{d.ad}: {d.sayi}</li>)}
      </ul>
    </>
  );
}
