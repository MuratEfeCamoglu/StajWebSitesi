import { cacheLife } from "next/cache";
import { PHASE_PRODUCTION_BUILD } from "next/constants";
import { StajSayfasi } from "@/components/StajSayfasi";
import { API_URL, type Bilgi } from "@/lib/api";

/** Saatte bir arka planda yenilenir. expire uzun: ziyaretçi hiçbir zaman uyuyan backend'i beklemez. */
async function bilgiGetir(): Promise<Bilgi | null> {
  "use cache";
  cacheLife({ stale: 300, revalidate: 3600, expire: 31536000 });
  try {
    const res = await fetch(`${API_URL}/bilgi`, { signal: AbortSignal.timeout(45_000) });
    if (!res.ok) throw new Error(`/bilgi ${res.status}`);
    return await res.json();
  } catch (e) {
    // Yayın sırasında backend kapalıysa derleme bozulmasın: içeriği tarayıcı yükler.
    if (process.env.NEXT_PHASE === PHASE_PRODUCTION_BUILD) return null;
    throw e; // Yenilemede hata: eski dolu sayfa yayında kalır.
  }
}

export default async function Page() {
  return <StajSayfasi ilkBilgi={await bilgiGetir()} />;
}
