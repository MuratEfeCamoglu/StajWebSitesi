"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState } from "react";
import { motion } from "motion/react";
import {
  ArrowLeft, Bell, FilePlus2, FileStack, GraduationCap, House, LayoutGrid, LogOut, Menu, MessageCircleQuestion, Send, Settings,
  type LucideIcon,
} from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";
import { api, homeFor, token, type Role, type User } from "@/lib/api";
import { ChatWidget } from "./ChatWidget";

const UserContext = createContext<User | null>(null);
export const useUser = () => useContext(UserContext);

const NAV: Partial<Record<Role, { href: string; label: string; Icon: LucideIcon }[]>> = {
  ogrenci: [
    { href: "/basvurular", label: "Staj bilgileri", Icon: House },
    { href: "/basvurular/yeni", label: "Staj başvurusu yap", Icon: FilePlus2 },
    { href: "/basvurular/bildirimler", label: "Bildirimler", Icon: Bell },
  ],
  komisyon: [
    { href: "/komisyon", label: "Panel", Icon: LayoutGrid },
    { href: "/komisyon/basvurular", label: "Başvurular", Icon: FileStack },
    { href: "/komisyon/gonderimler", label: "Büro gönderimleri", Icon: Send },
    { href: "/komisyon/sorular", label: "Öğrenci soruları", Icon: MessageCircleQuestion },
    { href: "/komisyon/bildirimler", label: "Bildirimler", Icon: Bell },
    { href: "/komisyon/ayarlar", label: "Ayarlar", Icon: Settings },
  ],
  danisman: [{ href: "/danisman", label: "Tamamlanan stajlar", Icon: GraduationCap }],
};

/** Giriş gerektiren sayfaların çerçevesi: token yoksa /giris'e, rol uymuyorsa kendi ana sayfasına yollar. */
export function Shell({ role, children }: { role: Role; children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [unread, setUnread] = useState(0);
  const [menu, setMenu] = useState(false);

  // Bildirim merkezi rozeti: sayfa değişince ve bildirimler okununca yenilenir.
  useEffect(() => {
    if (!user || role === "danisman") return;
    const refresh = () => api.unread().then((r) => setUnread(r.sayi)).catch(() => {});
    refresh();
    window.addEventListener("bildirim-okundu", refresh);
    return () => window.removeEventListener("bildirim-okundu", refresh);
  }, [user, role, path]);

  useEffect(() => {
    if (!token.get()) {
      router.replace(`/giris?next=${encodeURIComponent(path)}`);
      return;
    }
    api.me()
      .then((u) => (u.role === role ? setUser(u) : router.replace(homeFor(u.role))))
      .catch(() => router.replace("/giris"));
  }, [router, role, path]);

  function logout() {
    token.clear();
    router.replace("/");
  }

  if (!user) return <Yukleniyor className="mx-auto w-full max-w-7xl px-4 py-24" />;

  const links = (NAV[role] ?? []).map((n) => ({
    ...n,
    active: n.href === homeFor(role) ? path === n.href || new RegExp(`^${n.href}/\\d`).test(path) : path.startsWith(n.href),
    badge: n.href.endsWith("/bildirimler") && unread > 0 && (
      <span className="rounded-full bg-rose-700 px-1.5 text-xs leading-5 tabular-nums text-white" aria-label={`${unread} okunmamış`}>
        {unread}
      </span>
    ),
  }));

  return (
    <UserContext.Provider value={user}>
      <header className="sticky top-0 z-40 mx-auto w-full max-w-7xl px-3 pt-3 sm:px-4 sm:pt-4">
        <div className="flex items-center gap-3 rounded-3xl border bg-card/90 px-3 py-2 shadow-[0_6px_20px_-14px_rgb(22_29_63/0.35)] backdrop-blur-md">
          <Link href={homeFor(role)} className="shrink-0 px-2 font-bold tracking-tight">Staj Otomasyonu</Link>
          <nav aria-label="Ana menü" className="hidden min-w-0 flex-1 gap-0.5 text-sm lg:flex">
            {links.map(({ href, label, Icon, active, badge }) => (
              <Link key={href} href={href} aria-current={active ? "page" : undefined}
                    className={`relative flex items-center gap-1.5 whitespace-nowrap rounded-full px-3 py-2 font-medium transition-colors ${
                      active ? "text-primary-foreground" : "text-muted-foreground hover:bg-muted hover:text-foreground"}`}>
                {active && (
                  <motion.span layoutId="menu-secili" className="absolute inset-0 rounded-full bg-primary"
                               transition={{ type: "spring", stiffness: 500, damping: 40 }} />
                )}
                <Icon className="relative size-4 shrink-0" aria-hidden />
                <span className="relative">{label}</span>
                {badge && <span className="relative">{badge}</span>}
              </Link>
            ))}
          </nav>
          <div className="ml-auto flex items-center gap-1 text-sm">
            <span className="hidden max-w-48 truncate px-2 text-right leading-tight sm:block">
              <span className="font-medium">{user.ad_soyad}</span>
              {user.ogrenci_no && <span className="block text-xs tabular-nums text-muted-foreground">{user.ogrenci_no}</span>}
            </span>
            <Button variant="ghost" size="icon" onClick={logout} aria-label="Çıkış yap" title="Çıkış yap" className="hidden lg:inline-flex">
              <LogOut />
            </Button>
            <Sheet open={menu} onOpenChange={setMenu}>
              <SheetTrigger asChild>
                <Button variant="ghost" size="icon" aria-label="Menüyü aç" className="lg:hidden"><Menu /></Button>
              </SheetTrigger>
              <SheetContent aria-describedby={undefined}>
                <SheetHeader>
                  <SheetTitle>{user.ad_soyad}</SheetTitle>
                  {user.ogrenci_no && <p className="text-sm tabular-nums text-muted-foreground">{user.ogrenci_no}</p>}
                </SheetHeader>
                <nav aria-label="Mobil menü" className="flex flex-col gap-1 px-3 pb-4">
                  {links.map(({ href, label, Icon, active, badge }) => (
                    <Link key={href} href={href} onClick={() => setMenu(false)} aria-current={active ? "page" : undefined}
                          className={`flex items-center gap-2.5 rounded-xl px-3 py-3 font-medium transition-colors ${
                            active ? "bg-primary text-primary-foreground" : "hover:bg-muted"}`}>
                      <Icon className="size-4.5" aria-hidden /> {label} {badge}
                    </Link>
                  ))}
                  <Link href="/" className="mt-3 rounded-lg px-3 py-3 text-muted-foreground hover:bg-muted">Staj bilgi sayfası</Link>
                  <button onClick={logout} className="flex items-center gap-2.5 rounded-lg px-3 py-3 text-left text-muted-foreground hover:bg-muted">
                    <LogOut className="size-4.5" aria-hidden /> Çıkış yap
                  </button>
                </nav>
              </SheetContent>
            </Sheet>
          </div>
        </div>
      </header>
      <main key={path} className={cn("sayfa-gir mx-auto w-full max-w-7xl flex-1 px-4 pt-6 pb-8 sm:pt-8", role === "ogrenci" && "pb-28 sm:pb-8")}>
        {children}
      </main>
      <footer className="mx-auto w-full max-w-7xl px-6 pb-6 text-sm text-muted-foreground">
        <Link href="/" className="underline-offset-4 hover:underline">Staj bilgi sayfası</Link>
      </footer>
      {role === "ogrenci" && <ChatWidget />}
    </UserContext.Provider>
  );
}

/** Sayfa verisi gelene kadar Bento iskeleti. */
export function Yukleniyor({ className = "" }: { className?: string }) {
  return (
    <div role="status" className={className}>
      <span className="sr-only">Yükleniyor…</span>
      <div className="grid gap-4 sm:grid-cols-3" aria-hidden>
        <Skeleton className="h-44 rounded-3xl bg-secondary sm:col-span-2" />
        <Skeleton className="h-44 rounded-3xl bg-secondary" />
        <Skeleton className="h-32 rounded-3xl bg-secondary" />
        <Skeleton className="h-32 rounded-3xl bg-secondary sm:col-span-2" />
      </div>
    </div>
  );
}

export function BackLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link href={href} className="inline-flex items-center gap-1.5 text-sm font-medium text-muted-foreground hover:text-foreground">
      <ArrowLeft className="size-4" aria-hidden /> {children}
    </Link>
  );
}

export function ErrorNote({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <p role="alert" className="sallan rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
      {message}
    </p>
  );
}

/** Bağlantı ve dosya seçme etiketleri için; düğmelerde <Button> kullanın. */
export const btn = cn(buttonVariants());
export const btnGhost = cn(buttonVariants({ variant: "outline" }));
