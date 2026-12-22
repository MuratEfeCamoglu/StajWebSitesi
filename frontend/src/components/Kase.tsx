"use client";

import { motion } from "motion/react";

/** Kaşe: sayfa açılınca kâğıda bir kez basılır. Süs değil, özet: 2 staj × 20 iş günü. */
export function Kase({ className }: { className?: string }) {
  return (
    <motion.svg
      viewBox="0 0 200 200" role="img" aria-label="Toplam 40 iş günü: 2 staj, her biri 20 iş günü" className={className}
      initial={{ opacity: 0, scale: 1.7, rotate: -4 }} animate={{ opacity: 1, scale: 1, rotate: -11 }}
      transition={{ delay: 0.45, duration: 0.28, ease: [0.5, 0, 0.9, 0.4] }}
    >
      <defs>
        <path id="kase-ust" d="M 26 100 A 74 74 0 0 1 174 100" />
        <path id="kase-alt" d="M 17 100 A 83 83 0 0 0 183 100" />
      </defs>
      <g fill="none" stroke="currentColor">
        <circle cx="100" cy="100" r="95" strokeWidth="4" />
        <circle cx="100" cy="100" r="62" strokeWidth="2" />
      </g>
      <g fill="currentColor" textAnchor="middle" fontWeight="700">
        <text fontSize="17" letterSpacing="2"><textPath href="#kase-ust" startOffset="50%">Zorunlu staj</textPath></text>
        <text fontSize="14" letterSpacing="1.5"><textPath href="#kase-alt" startOffset="50%">2 staj × 20 gün</textPath></text>
        <text x="100" y="113" fontSize="60" fontWeight="800">40</text>
        <text x="100" y="135" fontSize="17">iş günü</text>
      </g>
    </motion.svg>
  );
}
