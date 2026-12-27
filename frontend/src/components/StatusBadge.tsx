interface StatusBadgeProps {
  status: string;
  variant?: "teal" | "navy" | "red" | "amber";
}

export function StatusBadge({ status, variant = "teal" }: StatusBadgeProps) {
  const styles = {
    teal: "bg-teal-50 text-teal-700 ring-teal-600/20",
    navy: "bg-slate-100 text-[#0A2540] ring-slate-600/20",
    red: "bg-rose-50 text-rose-700 ring-rose-600/20",
    amber: "bg-amber-50 text-amber-700 ring-amber-600/20",
  }[variant];

  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${styles}`}
    >
      {status}
    </span>
  );
}
