"use client";

import { AccessManagementPage, AppShell, AuthGate, EmptyState, VersionFooter } from "@dijione/design-system";
import type { NavSection } from "@dijione/design-system";
import { useTalentScope } from "@dijione/auth-client";
import { usePathname } from "next/navigation";
import {
  Briefcase,
  Building2,
  CalendarClock,
  FileText,
  KeyRound,
  LayoutDashboard,
  Link2,
  Tags,
  Users,
} from "lucide-react";

function TalentFlowContent({ children }: { children: React.ReactNode }) {
  const scope = useTalentScope();
  const pathname = usePathname();

  if (!scope) {
    return (
      <div className="flex min-h-screen items-center justify-center px-4">
        <EmptyState
          title="No DijiTalentFlow access"
          description="This persona does not hold a role in DijiTalentFlow. Switch to a persona with talent access from the user menu, or return to DijiOne Home."
          action={
            // Plain <a>, not next/link: this leaves talent-web's zone
            // entirely (back to the shell's own root), so it must not be
            // prefixed with this app's basePath.
            // eslint-disable-next-line @next/next/no-html-link-for-pages
            <a href="/" className="text-sm font-medium text-dt-burnt-orange underline underline-offset-2">
              Back to DijiOne Home
            </a>
          }
        />
      </div>
    );
  }

  // View as Client renders the external workspace full-screen, never inside
  // the internal shell (talent-api still authorises every request).
  if (pathname?.startsWith("/preview/") && scope.isStaff) return <>{children}</>;

  // Messages/Documents deliberately not in the top-level nav (DijiTalentFlow
  // simplification, approved plan §I.5): both are empty in the real dataset
  // and have no write UI of their own — they only ever aggregate each
  // request's own Messages/Documents tab (still fully intact in
  // RequestDetail). No code or data was removed; this is a nav-visibility
  // trim only, reversible by adding the two entries back.
  const clientSections: NavSection[] = [
    {
      items: [
        { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
        { label: "My Requests", href: "/requests", icon: Briefcase },
        { label: "Candidates", href: "/candidates", icon: Users },
        { label: "Interviews", href: "/interviews", icon: CalendarClock },
      ],
    },
  ];

  const staffSections: NavSection[] = [
    {
      items: [{ label: "Operations Dashboard", href: "/dashboard", icon: LayoutDashboard }],
    },
    {
      label: "Talent Operations",
      items: [
        { label: "Client Portfolios", href: "/clients", icon: Building2 },
        { label: "All Requests", href: "/requests", icon: Briefcase },
        { label: "Candidate Pool", href: "/candidates", icon: Users },
        { label: "Applications", href: "/applications", icon: FileText },
        { label: "Interview Manager", href: "/interviews", icon: CalendarClock },
        { label: "Recruitment Postings", href: "/postings", icon: Tags },
        { label: "Client Access Links", href: "/access-links", icon: Link2 },
      ],
    },
  ];

  const accessItem = { label: "Access", href: "/access", icon: KeyRound };
  if (scope.canManageAccess && !scope.accessAdminOnly) {
    staffSections.push({ label: "Management", items: [accessItem] });
  }
  const adminOnlySections: NavSection[] = [{ label: "Management", items: [accessItem] }];

  return (
    <AppShell
      roleContext="talent-flow"
      eyebrow="by Dijital Team"
      title="DijiTalentFlow"
      topNavTitle={
        scope.accessAdminOnly ? "Access Management" : scope.isStaff ? "Talent Acquisition Workspace" : "Client Workspace"
      }
      sections={scope.accessAdminOnly ? adminOnlySections : scope.isStaff ? staffSections : clientSections}
      footer={
        <VersionFooter
          appName="DijiTalentFlow"
          version={process.env.NEXT_PUBLIC_APP_VERSION ?? "0.0.0"}
          gitSha={process.env.NEXT_PUBLIC_GIT_SHA ?? "dev"}
          // releaseDate intentionally omitted — not wired to a runtime
          // RELEASE_DATE source yet (round 3 only did this for birthday-web).
        />
      }
    >
      {scope.accessAdminOnly ? (
        // No business role: every page but Access would only be refused by talent-api.
        <AccessManagementPage moduleKey="talent-flow" appName="DijiTalentFlow" />
      ) : (
        children
      )}
    </AppShell>
  );
}

export function TalentShell({ children }: { children: React.ReactNode }) {
  return (
    <AuthGate>
      <TalentFlowContent>{children}</TalentFlowContent>
    </AuthGate>
  );
}
