/** One consistent way to show hour amounts across DijiAtWork. */
export function hm(minutes: number | null | undefined): string {
  if (minutes == null) return "—";
  const m = Math.max(0, Math.round(minutes));
  const h = Math.floor(m / 60);
  const r = m % 60;
  if (h === 0) return `${r}m`;
  return r === 0 ? `${h}h` : `${h}h ${r}m`;
}

/** Share of the required work done, 0–100, or null when the requirement isn't known. */
export function progress(worked: number, required: number | null | undefined): number | null {
  if (required == null) return null;
  if (required === 0) return 100;
  return Math.min(100, Math.round((Math.max(0, worked) / required) * 100));
}
