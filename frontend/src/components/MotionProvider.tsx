"use client";

import { MotionConfig } from "motion/react";

/** İşletim sisteminde "hareketi azalt" açıksa Motion konum/ölçek animasyonlarını atlar. */
export function MotionProvider({ children }: { children: React.ReactNode }) {
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}
