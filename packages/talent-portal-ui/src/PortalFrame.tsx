"use client";

import { BrandLogo } from "@dijione/design-system";
import { Briefcase, CalendarClock, LayoutDashboard } from "lucide-react";
import Link from "next/link";

import { usePortalSource } from "./source";

const NAV = [
  { label: "Overview", path: "/", icon: LayoutDashboard },
  { label: "Requests", path: "/requests", icon: Briefcase },
  { label: "Interviews", path: "/interviews", icon: CalendarClock },
];

function isActive(current: string, path: string): boolean {
  return path === "/" ? current === "/" : current === path || current.startsWith(`${path}/`);
}

/**
 * The Client Talent Review Workspace frame — header, navigation, content
 * column and footer. `currentPath` is the portal-relative path ("/requests/3")
 * so the active item is right on every host. `action` is the header's
 * right-hand control (Sign out on the portal, Exit preview in a preview).
 */
export function PortalFrame({
  currentPath,
  action,
  footer,
  children,
}: {
  currentPath: string;
  action?: React.ReactNode;
  footer?: React.ReactNode;
  children: React.ReactNode;
}) {
  const src = usePortalSource();
  return (
    <div className="flex min-h-screen flex-col bg-dt-background">
      <header className="border-b border-dt-border bg-dt-surface">
        <div className="mx-auto flex w-full max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            {/* 120px = the guideline's minimum on-screen wordmark width. */}
            <BrandLogo width={120} />
            <div className="min-w-0 border-l border-dt-border pl-3">
              <p className="text-xs font-semibold uppercase tracking-wide text-dt-text-secondary">Dijital Team</p>
              <h1 className="truncate text-base font-semibold text-dt-text-primary sm:text-lg">
                Client Talent Review Workspace
              </h1>
            </div>
          </div>
          {action}
        </div>
        <nav aria-label="Workspace" className="mx-auto flex w-full max-w-5xl gap-1 overflow-x-auto px-2 sm:px-4">
          {NAV.map(({ label, path, icon: Icon }) => {
            const active = isActive(currentPath, path);
            return (
              <Link
                key={path}
                href={src.href(path)}
                aria-current={active ? "page" : undefined}
                className={`inline-flex shrink-0 items-center gap-1.5 border-b-2 px-3 py-2.5 text-sm font-medium transition focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dt-orange ${
                  active
                    ? "border-dt-orange text-dt-text-primary"
                    : "border-transparent text-dt-text-secondary hover:text-dt-text-primary"
                }`}
              >
                <Icon className="size-4" aria-hidden />
                {label}
              </Link>
            );
          })}
        </nav>
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-6 sm:px-6 sm:py-8">{children}</main>
      {footer}
    </div>
  );
}
