export type BadgeVariant = "teal" | "navy" | "red" | "amber" | "slate";

interface StatusBadgeProps {
  status: string;
  variant?: BadgeVariant;
}

export function resolveSemanticVariant(status: string): BadgeVariant {
  const s = status.trim().toUpperCase();
  if (
    s.includes("REVOKED") ||
    s.includes("INVALID") ||
    s.includes("TAMPER") ||
    s.includes("CRITICAL") ||
    s.includes("FAILED") ||
    s.includes("ERROR") ||
    s.includes("UNAVAILABLE") ||
    s.includes("UNREACHABLE")
  ) {
    return "red";
  }
  if (
    s.includes("AMENDED") ||
    s.includes("WARN") ||
    s.includes("SUSPICIOUS") ||
    s.includes("UNABLE") ||
    s.includes("UNTRUSTED") ||
    s.includes("PENDING") ||
    s.includes("STALE")
  ) {
    return "amber";
  }
  if (
    s.includes("VALID") ||
    s.includes("VERIFIED") ||
    s.includes("ISSUED") ||
    s.includes("HEALTHY") ||
    s.includes("ONLINE") ||
    s.includes("ACTIVE") ||
    s.includes("PASS") ||
    s.includes("CONNECTED")
  ) {
    return "teal";
  }
  if (s === "—" || s === "-" || s === "N/A") {
    return "slate";
  }
  return "navy";
}

export function StatusBadge({ status, variant }: StatusBadgeProps) {
  const resolved = variant ?? resolveSemanticVariant(status);
  const styles: Record<BadgeVariant, string> = {
    teal: "bg-teal-50 text-teal-800 ring-teal-600/25",
    navy: "bg-slate-100 text-[#0A2540] ring-slate-600/20",
    red: "bg-rose-50 text-rose-800 ring-rose-600/25",
    amber: "bg-amber-50 text-amber-800 ring-amber-600/25",
    slate: "bg-slate-50 text-slate-600 ring-slate-300/80",
  };

  return (
    <span
      className={`inline-flex shrink-0 items-center whitespace-nowrap rounded-full px-2.5 py-0.5 text-[11px] font-semibold tracking-wide ring-1 ring-inset ${styles[resolved]}`}
    >
      {status}
    </span>
  );
}
