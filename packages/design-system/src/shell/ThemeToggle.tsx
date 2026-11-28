"use client";

import { Monitor, Moon, Sun } from "lucide-react";
import { cn } from "../utils";
import { useTheme, type ThemePreference } from "./ThemeProvider";

const OPTIONS: { value: ThemePreference; Icon: typeof Sun; label: string }[] = [
  { value: "light", Icon: Sun, label: "Light" },
  { value: "dark", Icon: Moon, label: "Dark" },
  { value: "system", Icon: Monitor, label: "System" },
];

/** Three-way Light / Dark / System appearance selector.
 *  Renders a compact segmented control. `compact` hides text labels (icons only). */
export function ThemeToggle({ compact = false }: { compact?: boolean }) {
  const { preference, setPreference } = useTheme();

  return (
    <div
      role="group"
      aria-label="Appearance preference"
      className="flex items-center rounded-lg bg-dt-surface-warm p-0.5 gap-0.5"
    >
      {OPTIONS.map(({ value, Icon, label }) => {
        const active = preference === value;
        return (
          <button
            key={value}
            type="button"
            onClick={() => setPreference(value)}
            aria-label={`${label} theme`}
            aria-pressed={active}
            title={label}
            className={cn(
              "flex items-center gap-1.5 rounded-md px-2 py-1 text-xs font-medium transition-all duration-150",
              active
                ? "bg-dt-surface text-dt-text-primary shadow-sm"
                : "text-dt-text-secondary hover:text-dt-text-primary"
            )}
          >
            <Icon className="size-3 shrink-0" aria-hidden />
            {!compact && <span>{label}</span>}
          </button>
        );
      })}
    </div>
  );
}
