import { Badge } from "@/components/ui/badge";
import type { AppStatus } from "@/lib/api";
import { STATUS } from "@/lib/labels";

export function StatusBadge({ status }: { status: AppStatus }) {
  const s = STATUS[status];
  return <Badge className={`ring-1 ring-inset ${s.tone}`}>{s.label}</Badge>;
}
