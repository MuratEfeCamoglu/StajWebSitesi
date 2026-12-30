import type { Metadata, Viewport } from "next";
import { Archivo } from "next/font/google";
import { MotionProvider } from "@/components/MotionProvider";
import { TEMA_BETIGI } from "@/lib/tema";
import "./globals.css";

/** Genişlik ekseni (wdth) başlıkların ekranla birlikte daralıp genişlemesi için. */
const archivo = Archivo({ subsets: ["latin", "latin-ext"], axes: ["wdth"], variable: "--font-archivo" });

export const metadata: Metadata = {
  title: "Staj Otomasyonu",
  description: "Dijital staj başvuru ve takip (ders projesi, sahte veri)",
};

/** iPhone çentiği: sabit sohbet düğmesi güvenli alana göre yerleşir. */
export const viewport: Viewport = { viewportFit: "cover", themeColor: "#10132a" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="tr" data-scroll-behavior="smooth" className={`dark h-full antialiased ${archivo.variable}`} suppressHydrationWarning>
      <head>
        {/* İlk boyamadan önce çalışır: kayıtlı açık tema koyu görünüp sonra değişmez. */}
        <script dangerouslySetInnerHTML={{ __html: TEMA_BETIGI }} />
      </head>
      <body className="flex min-h-full flex-col">
        <MotionProvider>{children}</MotionProvider>
      </body>
    </html>
  );
}
