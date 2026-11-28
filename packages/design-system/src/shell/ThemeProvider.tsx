"use client";

import { createContext, useContext, useEffect, useRef, useState } from "react";

export type ThemePreference = "light" | "dark" | "system";

const STORAGE_KEY = "dijione-theme-preference";

type ThemeContextValue = {
  preference: ThemePreference;
  setPreference: (p: ThemePreference) => void;
  /** The resolved visual theme currently applied to the document. */
  resolved: "light" | "dark";
};

const ThemeContext = createContext<ThemeContextValue>({
  preference: "system",
  setPreference: () => {},
  resolved: "light",
});

export function useTheme(): ThemeContextValue {
  return useContext(ThemeContext);
}

function getOsPreference(): "light" | "dark" {
  if (typeof window === "undefined") return "light";
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function resolveTheme(pref: ThemePreference): "light" | "dark" {
  if (pref === "system") return getOsPreference();
  return pref;
}

function applyTheme(theme: "light" | "dark"): void {
  document.documentElement.setAttribute("data-theme", theme);
}

function readSavedPreference(): ThemePreference {
  try {
    const v = localStorage.getItem(STORAGE_KEY);
    if (v === "light" || v === "dark" || v === "system") return v;
  } catch {
    /* storage unavailable */
  }
  return "system";
}

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [preference, setPreferenceState] = useState<ThemePreference>("system");
  const [resolved, setResolved] = useState<"light" | "dark">("light");
  const mounted = useRef(false);

  // On mount: read saved preference and apply without causing a flash
  // (the anti-flash inline script already set data-theme correctly, so
  // we just sync state to match what is already on the DOM).
  useEffect(() => {
    if (mounted.current) return;
    mounted.current = true;
    const pref = readSavedPreference();
    setPreferenceState(pref);
    const r = resolveTheme(pref);
    setResolved(r);
    // The anti-flash script may have already set this; writing it again
    // is idempotent and ensures ThemeProvider stays the authority.
    applyTheme(r);
  }, []);

  // Keep DOM in sync whenever preference changes and subscribe to OS changes
  useEffect(() => {
    const r = resolveTheme(preference);
    setResolved(r);
    applyTheme(r);

    if (preference === "system") {
      const mq = window.matchMedia("(prefers-color-scheme: dark)");
      const handler = () => {
        const next = getOsPreference();
        setResolved(next);
        applyTheme(next);
      };
      mq.addEventListener("change", handler);
      return () => mq.removeEventListener("change", handler);
    }
  }, [preference]);

  function setPreference(p: ThemePreference): void {
    setPreferenceState(p);
    try {
      localStorage.setItem(STORAGE_KEY, p);
    } catch {
      /* storage unavailable */
    }
  }

  return (
    <ThemeContext.Provider value={{ preference, setPreference, resolved }}>
      {children}
    </ThemeContext.Provider>
  );
}
