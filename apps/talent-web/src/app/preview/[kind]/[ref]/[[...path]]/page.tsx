"use client";

import { Button, EmptyState, LoadingState } from "@dijione/design-system";
import {
  CandidateReviewScreen,
  InterviewsScreen,
  OverviewScreen,
  PortalDataProvider,
  PortalFrame,
  RequestDetailScreen,
  RequestsScreen,
  type PortalDataSource,
} from "@dijione/talent-portal-ui";
import { useQuery } from "@tanstack/react-query";
import { Eye, LogOut } from "lucide-react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useMemo } from "react";

import {
  ApiError,
  getPreviewCandidate,
  getPreviewContext,
  getPreviewDashboard,
  getPreviewRequest,
  listPreviewInterviews,
  listPreviewRequestCandidates,
  listPreviewRequests,
  type PreviewKind,
} from "@/lib/api";
import { parseScreen, safeReturnPath } from "@/lib/preview";

export default function ClientPreviewPage() {
  return (
    <Suspense fallback={<LoadingState label="Opening client preview…" />}>
      <ClientPreview />
    </Suspense>
  );
}

function ClientPreview() {
  const params = useParams<{ kind: string; ref: string; path?: string[] }>();
  const search = useSearchParams();
  const router = useRouter();
  const kind = params.kind as PreviewKind;
  const ref = decodeURIComponent(params.ref);
  const validKind = kind === "grant" || kind === "client";
  const returnTo = safeReturnPath(search.get("from"), kind === "grant" ? "/access-links" : "/clients");
  const fromQuery = `?from=${encodeURIComponent(returnTo)}`;

  const context = useQuery({
    queryKey: ["client-preview", kind, ref, "context"],
    queryFn: () => getPreviewContext(kind, ref),
    enabled: validKind,
    retry: false,
  });

  const source = useMemo<PortalDataSource>(
    () => ({
      getDashboard: () => getPreviewDashboard(kind, ref),
      listRequests: () => listPreviewRequests(kind, ref),
      getRequest: (id) => getPreviewRequest(kind, ref, id),
      listRequestCandidates: (id) => listPreviewRequestCandidates(kind, ref, id),
      getCandidateReview: (id) => getPreviewCandidate(kind, ref, id),
      listInterviews: () => listPreviewInterviews(kind, ref),
      href: (path) => `/preview/${kind}/${encodeURIComponent(ref)}${path === "/" ? "" : path}${fromQuery}`,
      cacheKey: ["client-preview", kind, ref],
      isNotFound: (error) => error instanceof ApiError && error.status === 404,
    }),
    [kind, ref, fromQuery],
  );

  const exit = () => router.push(returnTo);
  const screen = parseScreen(params.path);
  const portalPath = "/" + (params.path ?? []).join("/");

  if (!validKind) {
    return <PreviewUnavailable onExit={exit} />;
  }
  if (context.isLoading) return <LoadingState label="Opening client preview…" />;
  if (context.isError || !context.data) {
    const denied = context.error instanceof ApiError && [403, 404].includes(context.error.status);
    return <PreviewUnavailable onExit={exit} denied={denied} />;
  }

  const ctx = context.data;
  return (
    <div className="flex min-h-screen flex-col">
      <div
        role="status"
        className="sticky top-0 z-40 border-b-2 border-dt-burnt-orange bg-dt-cream"
      >
        <div className="mx-auto flex w-full max-w-5xl flex-wrap items-center justify-between gap-2 px-4 py-2 sm:px-6">
          <div className="flex min-w-0 items-center gap-2 text-sm text-dt-text-primary">
            <Eye className="size-4 shrink-0 text-dt-burnt-orange" aria-hidden />
            <p className="min-w-0">
              <strong>Viewing as {ctx.client_name} — Read-only Preview</strong>
              <span className="ml-2 text-xs text-dt-text-secondary">
                {ctx.kind === "grant"
                  ? `Access link ${ctx.grant_public_id} · ${ctx.grant_status?.toLowerCase()}`
                  : "Client-level view · no access link implied"}
                {" · Nothing you do here changes data or notifies the client."}
              </span>
            </p>
          </div>
          <Button size="sm" variant="secondary" onClick={exit}>
            <LogOut className="mr-1.5 size-4" aria-hidden />
            Exit preview
          </Button>
        </div>
      </div>
      <PortalDataProvider source={source}>
        <PortalFrame currentPath={portalPath}>
          {screen.kind === "overview" && <OverviewScreen />}
          {screen.kind === "requests" && <RequestsScreen />}
          {screen.kind === "request" && <RequestDetailScreen id={screen.id} />}
          {screen.kind === "candidate" && <CandidateReviewScreen applicationId={screen.id} />}
          {screen.kind === "interviews" && <InterviewsScreen />}
          {screen.kind === "unknown" && (
            <EmptyState title="Page not found" description="This page does not exist in the client workspace." />
          )}
        </PortalFrame>
      </PortalDataProvider>
    </div>
  );
}

function PreviewUnavailable({ onExit, denied = true }: { onExit: () => void; denied?: boolean }) {
  return (
    <div className="flex min-h-screen items-center justify-center px-4">
      <EmptyState
        title={denied ? "Preview not available" : "Couldn't open the preview"}
        description={
          denied
            ? "You don't have permission to preview this client, or it no longer exists."
            : "Something went wrong. Try again in a moment."
        }
        action={<Button onClick={onExit}>Exit preview</Button>}
      />
    </div>
  );
}
