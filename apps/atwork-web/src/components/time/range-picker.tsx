"use client";

import { useState } from "react";
import { DateRange } from "@/components/ui";
import { addDays } from "@/lib/format";

export type Range = { from: string; to: string };
type Preset = "this-week" | "last-week" | "this-month" | "custom";

/** Monday-based weeks, in the business time zone's "today". */
export function presetRange(preset: Exclude<Preset, "custom">, today: string): Range {
  const weekday = (new Date(`${today}T00:00:00Z`).getUTCDay() + 6) % 7; // Monday = 0
  const monday = addDays(today, -weekday);
  if (preset === "this-week") return { from: monday, to: today };
  if (preset === "last-week") return { from: addDays(monday, -7), to: addDays(monday, -1) };
  return { from: `${today.slice(0, 8)}01`, to: today };
}

const LABEL: Record<Preset, string> = { "this-week": "This week", "last-week": "Last week", "this-month": "This month", custom: "Custom" };

export function RangePicker({ value, today, onChange }: { value: Range; today: string; onChange: (r: Range) => void }) {
  const match = (["this-week", "last-week", "this-month"] as const).find((p) => {
    const r = presetRange(p, today);
    return r.from === value.from && r.to === value.to;
  });
  const [preset, setPreset] = useState<Preset>(match ?? "custom");
  return (
    <div className="space-y-3">
      <div role="radiogroup" aria-label="Date range" className="inline-flex flex-wrap gap-1 rounded-xl border border-dt-border bg-dt-surface p-1">
        {(Object.keys(LABEL) as Preset[]).map((p) => (
          <button key={p} type="button" role="radio" aria-checked={preset === p}
            className={`rounded-lg px-3 py-1.5 text-sm font-medium focus-visible:outline-2 focus-visible:outline-dt-orange ${preset === p ? "bg-dt-orange text-white" : "text-dt-text-secondary hover:text-dt-text-primary"}`}
            onClick={() => { setPreset(p); if (p !== "custom") onChange(presetRange(p, today)); }}>
            {LABEL[p]}
          </button>
        ))}
      </div>
      {preset === "custom" && <DateRange from={value.from} to={value.to} onApply={(from, to) => onChange({ from, to })} />}
    </div>
  );
}
