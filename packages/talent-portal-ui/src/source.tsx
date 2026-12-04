"use client";

import type {
  ClientInterviewOut,
  ClientSafeCandidateOut,
  ExternalClientDashboardOut,
  ExternalTalentRequestOut,
} from "@dijione/contracts";
import { createContext, useContext } from "react";

/**
 * Where the Client Talent Review Workspace screens read their data from.
 *
 * The external portal supplies its magic-link session API
 * (`/api/talent/external/*`); talent-web's read-only "View as Client"
 * supplies the staff preview API (`/api/talent/preview/*`). Both back onto
 * the same talent-api projection, so the screens are identical — this
 * package is the one implementation of them. It is read-only by design: the
 * source has no write operation.
 */
export type PortalDataSource = {
  getDashboard: () => Promise<ExternalClientDashboardOut>;
  listRequests: () => Promise<ExternalTalentRequestOut[]>;
  getRequest: (id: number) => Promise<ExternalTalentRequestOut>;
  listRequestCandidates: (id: number) => Promise<ClientSafeCandidateOut[]>;
  getCandidateReview: (applicationId: number) => Promise<ClientSafeCandidateOut>;
  listInterviews: () => Promise<ClientInterviewOut[]>;
  /** Maps a portal path ("/requests/3") to this host's URL for it. */
  href: (path: string) => string;
  /** Distinguishes cache entries between hosts / previewed clients. */
  cacheKey: readonly unknown[];
  /** True when the error is a not-found (identical for every auth failure). */
  isNotFound: (error: unknown) => boolean;
};

const Ctx = createContext<PortalDataSource | null>(null);

export function PortalDataProvider({ source, children }: { source: PortalDataSource; children: React.ReactNode }) {
  return <Ctx.Provider value={source}>{children}</Ctx.Provider>;
}

export function usePortalSource(): PortalDataSource {
  const source = useContext(Ctx);
  if (!source) throw new Error("PortalDataProvider is missing");
  return source;
}
