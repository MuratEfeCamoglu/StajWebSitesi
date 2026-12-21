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

  if (!user) return <p className="p-10 text-center text-sm text-stone-500">Yükleniyor…</p>;

  return (
    <UserContext.Provider value={user}>
      <header className="border-b border-stone-200 bg-white">
        <div className={`mx-auto flex items-center justify-between px-5 py-3 ${role === "ogrenci" ? "max-w-4xl" : "max-w-7xl"}`}>
          <div className="flex items-center gap-6">
            <Link href={homeFor(role)} className="font-semibold tracking-tight text-stone-900">
              Staj Otomasyonu
            </Link>
            <nav className="flex gap-4 text-sm">
              {NAV[role]?.map((n) => {
                const active = n.href === homeFor(role) ? path === n.href || new RegExp(`^${n.href}/\\d`).test(path) : path.startsWith(n.href);
                return (
                  <Link key={n.href} href={n.href} aria-current={active ? "page" : undefined}
                        className={active ? "font-medium text-stone-900" : "text-stone-500 hover:text-stone-900"}>
                    {n.label}
                    {n.href.endsWith("/bildirimler") && unread > 0 && (
                      <span className="ml-1 rounded-full bg-rose-600 px-1.5 py-0.5 text-xs tabular-nums text-white"
                            aria-label={`${unread} okunmamış`}>{unread}</span>
                    )}
                  </Link>
                );
              })}
            </nav>
          </div>
          <div className="flex items-center gap-4 text-sm">
            <Link href="/" className="text-stone-500 hover:text-stone-900">Staj bilgi sayfası</Link>
            <span className="text-stone-600">
              {user.ad_soyad}
              {user.ogrenci_no && <span className="ml-1 text-stone-400">· {user.ogrenci_no}</span>}
            </span>
            <button onClick={logout} className="text-stone-500 underline-offset-4 hover:text-stone-900 hover:underline">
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

export const btn =
  "inline-flex items-center justify-center rounded-md bg-stone-900 px-4 py-2 text-sm font-medium text-white " +
  "hover:bg-stone-700 disabled:cursor-not-allowed disabled:opacity-50";
export const btnGhost =
  "inline-flex items-center justify-center rounded-md border border-stone-300 bg-white px-3 py-1.5 text-sm " +
  "text-stone-800 hover:bg-stone-50 disabled:opacity-50";
export const input =
  "w-full rounded-md border border-stone-300 bg-white px-3 py-2 text-sm text-stone-900 " +
  "focus:border-stone-900 focus:outline-none focus:ring-1 focus:ring-stone-900";
