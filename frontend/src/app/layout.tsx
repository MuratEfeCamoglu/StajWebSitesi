import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Staj Otomasyonu",
  description: "Dijital staj başvuru ve ön denetim (ders projesi, sahte veri)",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="tr" className="h-full antialiased">
      <body className="flex min-h-full flex-col bg-stone-50 text-stone-900">{children}</body>
    </html>
  );
}
