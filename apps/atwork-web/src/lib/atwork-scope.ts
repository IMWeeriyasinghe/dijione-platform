"use client";

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { request, useAuth } from "@dijione/auth-client";

// The role and permissions come from atwork-api's /me, which reads the
// verified token. This drives navigation only; the API enforces access.
export const PERM = {
  ACCESS: "atwork.access",
  READ_OWN: "atwork.attendance.read_own",
  RECORD_OWN: "atwork.attendance.record_own",
  REQUEST_OWN: "atwork.corrections.request_own",
  MANAGEMENT: "atwork.management.access",
  READ_ALL: "atwork.attendance.read",
  REVIEW: "atwork.corrections.review",
  APPROVE: "atwork.corrections.approve",
  REPORTS: "atwork.reports.read",
  EXPORT: "atwork.reports.export",
  SETTINGS: "atwork.settings.manage",
  AUDIT: "atwork.audit.read",
  ACCESS_MANAGE: "atwork.access.manage", // appointed access administrators (Management → Access)
  BP_ACCESS: "atwork.bp.access",         // Business Partner role — scoped management view
} as const;

export type AtworkScope = {
  role: string | null;
  permissions: string[];
};

export type AtworkMe = {
  user_id: number;
  full_name: string;
  module_access: boolean;
  role: string | null;
  permissions: string[];
};

export function resolveAtworkScope(me: AtworkMe | null | undefined): AtworkScope | null {
  if (!me?.module_access || !me.permissions.includes(PERM.ACCESS)) return null;
  return { role: me.role, permissions: [...me.permissions].sort() };
}

export function hasPermission(scope: AtworkScope | null | undefined, key: string): boolean {
  return Boolean(scope?.permissions.includes(key));
}

/** Areas open to full managers and, for their assigned employees only, Business Partners.
 * Matches atwork-api's `management_scope`: either kind of access, plus the area's permission. */
export function canManage(scope: AtworkScope | null | undefined, key: string): boolean {
  return (hasPermission(scope, PERM.MANAGEMENT) || hasPermission(scope, PERM.BP_ACCESS)) && hasPermission(scope, key);
}

/** Areas for full managers only (Settings, Audit). Matches `require_management_permission`. */
export function canFullyManage(scope: AtworkScope | null | undefined, key: string): boolean {
  return hasPermission(scope, PERM.MANAGEMENT) && hasPermission(scope, key);
}

export function useAtworkScope(): { loading: boolean; failed: boolean; scope: AtworkScope | null; retry: () => void } {
  const { user, loading } = useAuth();
  const me = useQuery({
    queryKey: ["atwork-me", user?.id],
    queryFn: () => request<AtworkMe>("/api/atwork/me"),
    enabled: Boolean(user),
    retry: false,
    staleTime: 60_000,
  });
  const { isLoading, isError, data, refetch } = me;
  return useMemo(
    () => ({
      loading: loading || (Boolean(user) && isLoading),
      failed: isError,
      scope: isError ? null : resolveAtworkScope(data),
      retry: () => void refetch(),
    }),
    [loading, user, isLoading, isError, data, refetch],
  );
}
