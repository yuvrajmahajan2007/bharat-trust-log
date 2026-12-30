export function SkeletonBlock({
  className = "",
  dark = false,
}: {
  className?: string;
  dark?: boolean;
}) {
  return (
    <div
      aria-hidden="true"
      className={`rounded-md ${dark ? "skeleton-shimmer-dark" : "skeleton-shimmer"} ${className}`}
    />
  );
}

export function KpiCardSkeleton() {
  return (
    <div className="sovereign-card rounded-2xl p-5 space-y-2.5">
      <SkeletonBlock className="h-3 w-24" />
      <SkeletonBlock className="h-7 w-16" />
      <SkeletonBlock className="h-3 w-32" />
    </div>
  );
}
