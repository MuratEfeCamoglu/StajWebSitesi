import type { AppStatus } from "@/lib/api";
import { STATUS } from "@/lib/labels";

export function StatusBadge({ status }: { status: AppStatus }) {
  const s = STATUS[status];
  return <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${s.tone}`}>{s.label}</span>;
}
