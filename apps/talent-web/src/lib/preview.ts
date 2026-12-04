// Helpers for the read-only View as Client route.

/** Only a same-app, root-relative path may be a return target. */
export function safeReturnPath(raw: string | null, fallback: string): string {
  if (!raw || !raw.startsWith("/") || raw.startsWith("//") || raw.includes("\\") || raw.includes(":")) {
    return fallback;
  }
  return raw;
}

type Screen =
  | { kind: "overview" }
  | { kind: "requests" }
  | { kind: "request"; id: number }
  | { kind: "candidate"; id: number }
  | { kind: "interviews" }
  | { kind: "unknown" };

export function parseScreen(path: string[] | undefined): Screen {
  const p = path ?? [];
  const id = Number(p[1]);
  if (p.length === 0) return { kind: "overview" };
  if (p[0] === "requests" && p.length === 1) return { kind: "requests" };
  if (p[0] === "requests" && p.length === 2 && Number.isInteger(id) && id > 0) return { kind: "request", id };
  if (p[0] === "candidates" && p.length === 2 && Number.isInteger(id) && id > 0) return { kind: "candidate", id };
  if (p[0] === "interviews" && p.length === 1) return { kind: "interviews" };
  return { kind: "unknown" };
}


/** Link into the preview from an internal screen, remembering where to return. */
export function previewHref(kind: "grant" | "client", ref: string | number, from: string): string {
  return `/preview/${kind}/${encodeURIComponent(String(ref))}?from=${encodeURIComponent(from)}`;
}
