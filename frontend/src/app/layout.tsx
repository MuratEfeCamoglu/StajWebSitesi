import type { Metadata, Viewport } from "next";
import { Archivo } from "next/font/google";
import { MotionProvider } from "@/components/MotionProvider";
import "./globals.css";

/** Genişlik ekseni (wdth) başlıkların ekranla birlikte daralıp genişlemesi için. */
const archivo = Archivo({ subsets: ["latin", "latin-ext"], axes: ["wdth"], variable: "--font-archivo" });

export const metadata: Metadata = {
  title: "Staj Otomasyonu",
  description: "Dijital staj başvuru ve ön denetim (ders projesi, sahte veri)",
};

/** iPhone çentiği: sabit sohbet düğmesi güvenli alana göre yerleşir. */
export const viewport: Viewport = { viewportFit: "cover", themeColor: "#fcfdff" };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="tr" data-scroll-behavior="smooth" className={`h-full antialiased ${archivo.variable}`}>
      <body className="flex min-h-full flex-col">
        <MotionProvider>{children}</MotionProvider>
      </body>
    </html>
  );
}
