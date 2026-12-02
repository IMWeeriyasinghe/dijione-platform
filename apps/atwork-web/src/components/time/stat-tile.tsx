/** A compact figure with a label. Unknown values show "—" with a reason, never a fake zero. */
export function StatTile({ label, value, hint, tone }: { label: string; value: string; hint?: string; tone?: "brand" | "warn" | "ok" }) {
  const color = tone === "brand" ? "text-dt-burnt-orange" : tone === "warn" ? "text-dt-warning" : tone === "ok" ? "text-dt-success" : "text-dt-text-primary";
  return (
    <div className="rounded-xl border border-dt-border bg-dt-surface p-4">
      <p className="text-xs font-medium text-dt-text-secondary">{label}</p>
      <p className={`mt-1 text-2xl font-semibold tabular-nums ${color}`}>{value}</p>
      {hint && <p className="mt-0.5 text-xs text-dt-text-secondary">{hint}</p>}
    </div>
  );
}
