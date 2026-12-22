"use client"

import type { ComponentProps, ReactNode } from "react"
import type { LucideIcon } from "lucide-react"
import { motion } from "motion/react"

import { cn } from "@/lib/utils"

/** Magic UI BentoGrid'den uyarlandı: 6 sütun, içeriğe göre yükseklik, kutular sırayla açılır. */
function BentoGrid({ className, ...props }: ComponentProps<typeof motion.div>) {
  return (
    <motion.div
      initial="gizli"
      animate="acik"
      transition={{ staggerChildren: 0.04 }}
      className={cn("grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6 lg:gap-4", className)}
      {...props}
    />
  )
}

/** Form nüshası renkleri. */
const TONE = {
  beyaz: "border-border bg-card",
  sari: "border-transparent bg-nusha-sari",
  pembe: "border-transparent bg-nusha-pembe",
  mavi: "border-transparent bg-nusha-mavi",
  murekkep: "border-transparent bg-primary text-primary-foreground",
}
type Tone = keyof typeof TONE

interface BentoCardProps extends Omit<ComponentProps<typeof motion.section>, "title" | "children"> {
  title?: ReactNode
  Icon?: LucideIcon
  /** Başlığın sağındaki bağlantı ya da rozet. */
  action?: ReactNode
  tone?: Tone
  children?: ReactNode
}

function BentoCard({ title, Icon, action, tone = "beyaz", className, children, ...props }: BentoCardProps) {
  return (
    <motion.section
      variants={{ gizli: { opacity: 0, scale: 0.97 }, acik: { opacity: 1, scale: 1 } }}
      transition={{ duration: 0.3, ease: "easeOut" }}
      className={cn("relative flex min-w-0 flex-col rounded-[1.25rem] border p-4 sm:rounded-3xl sm:p-5", TONE[tone], className)}
      {...props}
    >
      {title && (
        <div className="mb-3 flex items-start justify-between gap-3">
          <h2 className="flex items-center gap-2 text-base font-semibold">
            {Icon && <Icon className="size-4.5 shrink-0 opacity-70" aria-hidden />}
            {title}
          </h2>
          {action}
        </div>
      )}
      {children}
    </motion.section>
  )
}

export { BentoCard, BentoGrid, type Tone }
