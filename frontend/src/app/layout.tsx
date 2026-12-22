import type { Metadata } from "next";
import { Schibsted_Grotesk } from "next/font/google";
import { MotionProvider } from "@/components/MotionProvider";
import "./globals.css";

const schibsted = Schibsted_Grotesk({ subsets: ["latin", "latin-ext"], variable: "--font-schibsted" });

export const metadata: Metadata = {
  title: "Staj Otomasyonu",
  description: "Dijital staj başvuru ve ön denetim (ders projesi, sahte veri)",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="tr" data-scroll-behavior="smooth" className={`h-full antialiased ${schibsted.variable}`}>
      <body className="flex min-h-full flex-col">
        <MotionProvider>{children}</MotionProvider>
      </body>
    </html>
  );
}
