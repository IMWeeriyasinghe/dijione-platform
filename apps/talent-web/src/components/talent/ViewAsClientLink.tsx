"use client";

import { useTalentScope } from "@dijione/auth-client";
import { Eye } from "lucide-react";
import Link from "next/link";

import { previewHref } from "@/lib/preview";

/**
 * Entry point to the read-only View as Client preview. Rendered only for
 * CUSTOMER_SUCCESS / TA_MANAGER (``talent.requests.review``) — a UI hint;
 * talent-api authorises every preview request itself.
 */
export function ViewAsClientLink({
  kind,
  previewRef,
  from,
  clientName,
  compact = false,
  className = "",
}: {
  kind: "grant" | "client";
  previewRef: string | number;
  from: string;
  clientName: string;
  compact?: boolean;
  className?: string;
}) {
  const scope = useTalentScope();
  if (!scope?.canPreviewClients) return null;
  return (
    <Link
      href={previewHref(kind, previewRef, from)}
      title={`Open the client workspace as ${clientName} sees it (read-only)`}
      aria-label={compact ? `View as client: ${clientName}` : undefined}
      className={`inline-flex items-center gap-1.5 rounded-lg border border-dt-border bg-dt-surface px-2.5 py-1.5 text-xs font-medium text-dt-text-primary transition hover:border-dt-orange hover:text-dt-burnt-orange focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dt-orange ${className}`}
    >
      <Eye className="size-3.5" aria-hidden />
      {!compact && "View as client"}
    </Link>
  );
}
