"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState } from "react";
import { api, homeFor, token, type Role, type User } from "@/lib/api";
import { ChatWidget } from "./ChatWidget";

const UserContext = createContext<User | null>(null);
export const useUser = () => useContext(UserContext);

const NAV: Partial<Record<Role, { href: string; label: string }[]>> = {
  ogrenci: [
    { href: "/basvurular", label: "Staj bilgileri" },
    { href: "/basvurular/yeni", label: "Staj başvurusu yap" },
    { href: "/basvurular/bildirimler", label: "Bildirimler" },
  ],
  komisyon: [
    { href: "/komisyon", label: "Panel" },
    { href: "/komisyon/basvurular", label: "Başvurular" },
    { href: "/komisyon/gonderimler", label: "Büro gönderimleri" },
    { href: "/komisyon/sorular", label: "Öğrenci soruları" },
    { href: "/komisyon/bildirimler", label: "Bildirimler" },
    { href: "/komisyon/ayarlar", label: "Ayarlar" },
  ],
  danisman: [{ href: "/danisman", label: "Tamamlanan stajlar" }],
};

/** Giriş gerektiren sayfaların çerçevesi: token yoksa /giris'e, rol uymuyorsa kendi ana sayfasına yollar. */
export function Shell({ role, children }: { role: Role; children: React.ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const [user, setUser] = useState<User | null>(null);
  const [unread, setUnread] = useState(0);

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

  if (!user) return <p className="p-10 text-center text-sm text-slate-500">Yükleniyor…</p>;

  return (
    <UserContext.Provider value={user}>
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur">
        <div className={`mx-auto flex flex-wrap items-center justify-between gap-x-6 gap-y-2 px-5 py-2.5 ${role === "ogrenci" ? "max-w-4xl" : "max-w-7xl"}`}>
          <div className="flex flex-wrap items-center gap-x-5 gap-y-2">
            <Link href={homeFor(role)} className="flex items-center gap-2.5">
              <Logo />
              <span className="font-bold tracking-tight text-slate-900">Staj Otomasyonu</span>
              <span className="rounded-full bg-brand-50 px-2 py-0.5 text-xs font-semibold text-brand-700 ring-1 ring-inset ring-brand-200">
                {ROLE_LABEL[role]}
              </span>
            </Link>
            <nav className="flex flex-wrap gap-1 text-sm">
              {NAV[role]?.map((n) => {
                const active = n.href === homeFor(role) ? path === n.href || new RegExp(`^${n.href}/\\d`).test(path) : path.startsWith(n.href);
                return (
                  <Link key={n.href} href={n.href} aria-current={active ? "page" : undefined}
                        className={`rounded-md px-2.5 py-1.5 transition-colors ${active
                          ? "bg-brand-50 font-semibold text-brand-800"
                          : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"}`}>
                    {n.label}
                    {n.href.endsWith("/bildirimler") && unread > 0 && (
                      <span className="ml-1.5 rounded-full bg-rose-600 px-1.5 py-0.5 text-xs tabular-nums text-white"
                            aria-label={`${unread} okunmamış`}>{unread}</span>
                    )}
                  </Link>
                );
              })}
            </nav>
          </div>
          <div className="flex items-center gap-4 text-sm">
            <Link href="/" className="hidden text-slate-500 hover:text-brand-700 xl:inline">Staj bilgi sayfası</Link>
            <span className="flex items-center gap-2 text-slate-700" title={user.ad_soyad}>
              <span aria-hidden className="grid size-7 place-items-center rounded-full bg-brand-700 text-xs font-semibold text-white">
                {initials(user.ad_soyad)}
              </span>
              <span className="hidden xl:inline">
                {user.ad_soyad}
                {user.ogrenci_no && <span className="ml-1 text-slate-400">· {user.ogrenci_no}</span>}
              </span>
            </span>
            <button onClick={logout} className="rounded-md px-2 py-1 text-slate-500 hover:bg-slate-100 hover:text-slate-900">
              Çıkış
            </button>
          </div>
        </div>
      </header>
      <main className={`mx-auto w-full flex-1 px-5 py-8 ${role === "ogrenci" ? "max-w-4xl" : "max-w-7xl"}`}>
        {children}
      </main>
      {role === "ogrenci" && <ChatWidget />}
    </UserContext.Provider>
  );
}

export function ErrorNote({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <p role="alert" className="rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-800">
      {message}
    </p>
  );
}

const ROLE_LABEL: Record<Role, string> = { ogrenci: "Öğrenci", komisyon: "Komisyon", danisman: "Danışman" };

function initials(name: string): string {
  return name.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0]!.toLocaleUpperCase("tr")).join("");
}

/** Kurum işareti: lacivert zemin üzerinde kep simgesi. */
export function Logo({ className = "size-8" }: { className?: string }) {
  return (
    <span aria-hidden className={`grid shrink-0 place-items-center rounded-lg bg-brand-700 text-white shadow-sm ${className}`}>
      <svg viewBox="0 0 24 24" className="size-[60%]" fill="none" stroke="currentColor" strokeWidth="1.8"
           strokeLinecap="round" strokeLinejoin="round">
        <path d="M2 9.5 12 5l10 4.5-10 4.5L2 9.5Z" />
        <path d="M6 11.5V16c0 1.2 2.7 2.5 6 2.5s6-1.3 6-2.5v-4.5" />
        <path d="M22 9.5V14" stroke="var(--color-accent-400)" />
      </svg>
    </span>
  );
}

export const btn =
  "inline-flex items-center justify-center gap-2 rounded-lg bg-brand-700 px-4 py-2 text-sm font-semibold text-white " +
  "shadow-sm transition-colors hover:bg-brand-800 disabled:cursor-not-allowed disabled:opacity-50";
export const btnGhost =
  "inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm " +
  "font-medium text-slate-800 shadow-sm transition-colors hover:border-brand-300 hover:bg-brand-50 hover:text-brand-800 " +
  "disabled:opacity-50";
export const input =
  "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm " +
  "placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100";
