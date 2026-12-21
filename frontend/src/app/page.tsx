"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { api, homeFor, token } from "@/lib/api";

export default function Home() {
  const router = useRouter();
  useEffect(() => {
    if (!token.get()) {
      router.replace("/giris");
      return;
    }
    api.me().then((u) => router.replace(homeFor(u.role))).catch(() => router.replace("/giris"));
  }, [router]);
  return null;
}
