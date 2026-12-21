"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState } from "react";
import { api, token, type User } from "@/lib/api";

const UserContext = createContext<User | null>(null);
export const useUser = () => useContext(UserContext);

/** Giriş gerektiren sayfaların çerçevesi: token yoksa /giris'e yollar. */
export function Shell({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    if (!token.get()) {
      router.replace("/giris");
      return;
    }
    api.me().then(setUser).catch(() => router.replace("/giris"));
  }, [router]);

  function logout() {
    token.clear();
    router.replace("/giris");
  }

  if (!user) return <p className="p-10 text-center text-sm text-stone-500">Yükleniyor…</p>;

  return (
    <UserContext.Provider value={user}>
      <header className="border-b border-stone-200 bg-white">
        <div className="mx-auto flex max-w-4xl items-center justify-between px-5 py-3">
          <Link href="/basvurular" className="font-semibold tracking-tight text-stone-900">
            Staj Otomasyonu
          </Link>
          <div className="flex items-center gap-4 text-sm">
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
      <main className="mx-auto w-full max-w-4xl flex-1 px-5 py-8">
        {user.role === "ogrenci" ? (
          children
        ) : (
          <p className="rounded-lg border border-stone-200 bg-white p-6 text-stone-700">
            Komisyon ve danışman paneli sonraki adımda. Şimdilik API belgeleri:{" "}
            <a className="underline" href={`${process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000"}/docs`}>
              /docs
            </a>
          </p>
        )}
      </main>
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
