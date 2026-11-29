"use client";

import {
  AppShell,
  AuthGate,
  Button,
  EmptyState,
  ErrorState,
  LoadingState,
  VersionFooter,
  formatDateTime,
} from "@dijione/design-system";
import { listNotifications, request, useAuth, usePlatformAdmin, useTalentScope } from "@dijione/auth-client";
import { useQueries, useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ArrowRight,
  Bell,
  Briefcase,
  Cake,
  CalendarClock,
  CheckCircle2,
  Clock,
  Home,
  MapPin,
  ShieldCheck,
  Sparkles,
  Users,
  Zap,
} from "lucide-react";
import { useState } from "react";
import type { ModuleOut } from "@dijione/contracts";
import { MODULE_TALENT_FLOW } from "@dijione/contracts";
import { AppSearch } from "@/components/home/AppSearch";
import { type ModuleSummary, useRuntimeStatus } from "@/components/home/ModuleCard";
import {
  HEALTH_DISPLAY,
  HEALTH_TIMEOUT_MS,
  STATUS_POLL_MS,
  STATUS_STALE_MS,
  deriveModuleHealth,
  shouldRetryStatus,
  statusRetryDelay,
  summaryPathFor,
  type ModuleHealth,
} from "@/lib/module-status";
import { listModules } from "@/lib/api";

// ─── Module identity palette ─────────────────────────────────────────────────
// Each active application has its own colour identity in the bento grid.
// COMING_SOON modules (alerts, spark) use brand colours.
const MODULE_PALETTE: Record<
  string,
  { light: string; dark: string; iconGrad: string; labelBg: string; labelText: string }
> = {
  "talent-flow": {
    light: "#2563EB",
    dark: "#3B82F6",
    iconGrad: "linear-gradient(135deg, #1D4ED8 0%, #3B82F6 100%)",
    labelBg: "rgba(37,99,235,0.1)",
    labelText: "#1D4ED8",
  },
  birthday: {
    light: "#DB2777",
    dark: "#EC4899",
    iconGrad: "linear-gradient(135deg, #BE185D 0%, #EC4899 100%)",
    labelBg: "rgba(219,39,119,0.1)",
    labelText: "#BE185D",
  },
  onsite: {
    light: "#D97706",
    dark: "#F59E0B",
    iconGrad: "linear-gradient(135deg, #B45309 0%, #F59E0B 100%)",
    labelBg: "rgba(217,119,6,0.1)",
    labelText: "#B45309",
  },
  atwork: {
    light: "#059669",
    dark: "#10B981",
    iconGrad: "linear-gradient(135deg, #047857 0%, #10B981 100%)",
    labelBg: "rgba(5,150,105,0.1)",
    labelText: "#047857",
  },
  alerts: {
    light: "#9B1C1C",
    dark: "#E07530",
    iconGrad: "linear-gradient(135deg, #9B1C1C 0%, #C0521E 100%)",
    labelBg: "rgba(155,28,28,0.1)",
    labelText: "#9B1C1C",
  },
  spark: {
    light: "#7C3AED",
    dark: "#8B5CF6",
    iconGrad: "linear-gradient(135deg, #6D28D9 0%, #8B5CF6 100%)",
    labelBg: "rgba(124,58,237,0.1)",
    labelText: "#6D28D9",
  },
};

const DEFAULT_PALETTE = MODULE_PALETTE["talent-flow"];

function getModulePalette(key: string) {
  return MODULE_PALETTE[key] ?? DEFAULT_PALETTE;
}

// ─── Module icons (Lucide) ───────────────────────────────────────────────────
function ModuleIconEl({ iconKey, className }: { iconKey: string; className?: string }) {
  switch (iconKey) {
    case "Users":     return <Users className={className} />;
    case "Cake":      return <Cake className={className} />;
    case "Sparkles":  return <Sparkles className={className} />;
    case "MapPin":    return <MapPin className={className} />;
    case "Clock":     return <Clock className={className} />;
    case "BellAlert": return <Bell className={className} />;
    default:          return <Briefcase className={className} />;
  }
}

// ─── Greeting ────────────────────────────────────────────────────────────────
function greeting(): string {
  const h = new Date().getHours();
  if (h < 12) return "Good morning";
  if (h < 18) return "Good afternoon";
  return "Good evening";
}

function formattedDate(): string {
  return new Date().toLocaleDateString(undefined, {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
  });
}

// ─── BentoAppTile ─────────────────────────────────────────────────────────────
// Standalone bento card for a single active module; isolated health query.
function BentoAppTile({ module }: { module: ModuleOut }) {
  const palette = getModulePalette(module.key);
  const runtimeQuery = useRuntimeStatus(module.key, true);
  const health = deriveModuleHealth({
    isPending: runtimeQuery.isPending,
    isSuccess: runtimeQuery.isSuccess,
    error: runtimeQuery.error,
  });
  const display = HEALTH_DISPLAY[health];

  const content = (
    <div className="group relative flex h-full flex-col gap-3 overflow-hidden rounded-2xl border border-dt-border bg-dt-surface p-5 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-lg">
      {/* Per-module coloured top accent bar */}
      <div
        className="absolute inset-x-0 top-0 h-0.5 rounded-t-[inherit]"
        style={{ background: palette.iconGrad }}
      />
      {/* Icon */}
      <div
        className="flex size-10 shrink-0 items-center justify-center rounded-xl text-white shadow-sm"
        style={{ background: palette.iconGrad }}
      >
        <ModuleIconEl iconKey={module.icon} className="size-5" />
      </div>
      {/* Text */}
      <div className="flex-1 min-w-0">
        <p className="text-sm font-semibold text-dt-text-primary leading-snug">{module.name}</p>
        <p className="mt-0.5 text-xs text-dt-text-secondary line-clamp-2 leading-relaxed">{module.description}</p>
      </div>
      {/* Health + metric */}
      <div className="flex items-center justify-between gap-2 pt-1 border-t border-dt-border">
        <span
          className={`flex items-center gap-1 text-[11px] font-medium ${display.text}`}
          title={display.title}
        >
          <span
            className={`size-1.5 rounded-full shrink-0 ${display.dot}`}
            style={
              health === "HEALTHY"
                ? { background: palette.light }
                : undefined
            }
          />
          {display.label}
        </span>
        {health === "HEALTHY" && typeof runtimeQuery.data?.open_requests === "number" && (
          <span
            className="rounded-full px-2 py-0.5 text-[10px] font-semibold"
            style={{ background: palette.labelBg, color: palette.labelText }}
          >
            {runtimeQuery.data.open_requests} open
          </span>
        )}
        <ArrowRight
          className="size-3.5 shrink-0 ml-auto transition-transform group-hover:translate-x-0.5"
          style={{ color: palette.light }}
        />
      </div>
    </div>
  );

  // Full <a> so the whole tile is keyboard-accessible
  return (
    <a href={module.route} className="block h-full">
      {content}
    </a>
  );
}

// ─── DijiALERTS featured tile ─────────────────────────────────────────────────
const ALERTS_FEATURES = [
  "Employee SMS broadcasting",
  "Emergency & SOS communications",
  "Targeted employee group messaging",
  "Scheduled announcements",
  "Delivery status tracking",
];

function AlertsFeatureTile({ module }: { module: ModuleOut }) {
  return (
    <div className="relative flex h-full flex-col overflow-hidden rounded-2xl border border-dt-border bg-dt-surface">
      {/* Brand accent top bar */}
      <div className="absolute inset-x-0 top-0 h-0.5 bg-linear-to-r from-dt-red-deep via-dt-burnt-orange to-dt-orange rounded-t-[inherit]" />

      <div className="flex flex-1 flex-col gap-4 p-6 lg:flex-row lg:gap-8">
        {/* Left: identity + description */}
        <div className="flex flex-col gap-3 lg:w-64 lg:shrink-0">
          <div className="flex items-center gap-2">
            <div
              className="flex size-11 items-center justify-center rounded-xl text-white shadow-sm"
              style={{ background: MODULE_PALETTE.alerts.iconGrad }}
            >
              <Bell className="size-5" />
            </div>
            <span className="flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wide"
              style={{ background: MODULE_PALETTE.alerts.labelBg, color: MODULE_PALETTE.alerts.labelText }}>
              <span className="size-1.5 rounded-full animate-pulse" style={{ background: MODULE_PALETTE.alerts.light }} />
              Coming Soon
            </span>
          </div>
          <div>
            <p className="text-lg font-bold tracking-tight text-dt-text-primary">{module.name}</p>
            <p className="mt-1.5 text-sm text-dt-text-secondary leading-relaxed">{module.description}</p>
          </div>
        </div>

        {/* Divider */}
        <div className="hidden lg:block w-px bg-dt-border self-stretch" />
        <div className="lg:hidden h-px bg-dt-border" />

        {/* Right: capabilities */}
        <div className="flex flex-col justify-center gap-2.5 flex-1">
          <p className="text-xs font-semibold uppercase tracking-widest text-dt-text-secondary">Planned capabilities</p>
          <ul className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {ALERTS_FEATURES.map((feat) => (
              <li key={feat} className="flex items-start gap-2 text-sm text-dt-text-secondary">
                <CheckCircle2 className="size-3.5 mt-0.5 shrink-0 text-dt-orange" />
                {feat}
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}

// ─── DijiSpark muted tile ─────────────────────────────────────────────────────
function SparkTile({ module }: { module: ModuleOut }) {
  return (
    <div className="flex items-center gap-4 rounded-2xl border border-dt-border bg-dt-surface p-4">
      <div
        className="flex size-9 shrink-0 items-center justify-center rounded-xl text-white"
        style={{ background: MODULE_PALETTE.spark.iconGrad }}
      >
        <Zap className="size-4" />
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm font-semibold text-dt-text-primary">{module.name}</p>
        <p className="text-xs text-dt-text-secondary truncate">{module.description}</p>
      </div>
      <span className="shrink-0 rounded-full border border-dt-border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-dt-text-secondary">
        Coming soon
      </span>
    </div>
  );
}

// ─── Platform health compact tile ─────────────────────────────────────────────
function deriveAggregateHealth(states: ModuleHealth[]): {
  label: string;
  textClass: string;
  dotClass: string;
} {
  if (states.length === 0) return { label: "No services", textClass: "text-dt-text-secondary", dotClass: "bg-dt-text-secondary/40" };
  if (states.some((s) => s === "UNAVAILABLE")) return { label: "Degraded", textClass: "text-dt-danger", dotClass: "bg-dt-danger" };
  if (states.some((s) => s === "UNKNOWN")) return { label: "Status unclear", textClass: "text-dt-text-secondary", dotClass: "bg-dt-text-secondary/60" };
  if (states.some((s) => s === "CHECKING" || s === "STARTING" || s === "IDLE")) return { label: "Checking…", textClass: "text-dt-text-secondary", dotClass: "bg-dt-text-secondary/40" };
  if (states.every((s) => s === "HEALTHY")) return { label: "All systems", textClass: "text-dt-success", dotClass: "bg-dt-success" };
  return { label: "Partial", textClass: "text-dt-warning", dotClass: "bg-dt-warning" };
}

function PlatformHealthTile({ modules }: { modules: ModuleOut[] }) {
  const operational = modules.filter((m) => m.status !== "COMING_SOON");

  // Same query keys as HealthRow — React Query dedupes, no extra network requests.
  const healthQueries = useQueries({
    queries: operational.map((m) => ({
      queryKey: ["module-summary", m.key],
      queryFn: () =>
        request<ModuleSummary>(summaryPathFor(m.key), {
          signal: AbortSignal.timeout(HEALTH_TIMEOUT_MS),
        }),
      enabled: true,
      retry: shouldRetryStatus,
      retryDelay: statusRetryDelay,
      staleTime: STATUS_STALE_MS,
      refetchInterval: STATUS_POLL_MS,
      refetchOnWindowFocus: false,
    })),
  });

  const healthStates: ModuleHealth[] = healthQueries.map((q) =>
    deriveModuleHealth({ isPending: q.isPending, isSuccess: q.isSuccess, error: q.error })
  );
  const aggregate = deriveAggregateHealth(healthStates);

  return (
    <div className="flex h-full flex-col rounded-2xl border border-dt-border bg-dt-surface p-5">
      <div className="mb-4 flex items-center justify-between">
        <p className="text-xs font-semibold uppercase tracking-widest text-dt-text-secondary">Platform Health</p>
        <span className={`flex items-center gap-1 text-xs font-medium ${aggregate.textClass}`}>
          <span className={`size-1.5 rounded-full ${aggregate.dotClass}`} aria-hidden />
          {aggregate.label}
        </span>
      </div>
      <ul className="flex flex-col gap-0 flex-1">
        {operational.map((m) => (
          <HealthRow key={m.key} module={m} />
        ))}
      </ul>
    </div>
  );
}

function HealthRow({ module }: { module: ModuleOut }) {
  const q = useRuntimeStatus(module.key, true);
  const health = deriveModuleHealth({ isPending: q.isPending, isSuccess: q.isSuccess, error: q.error });
  const display = HEALTH_DISPLAY[health];
  return (
    <li className="flex items-center justify-between gap-2 py-2 border-b border-dt-border last:border-0">
      <span className="text-xs text-dt-text-secondary truncate">{module.name}</span>
      <span className={`flex items-center gap-1 text-[11px] font-medium shrink-0 ${display.text}`}>
        <span className={`size-1.5 rounded-full shrink-0 ${display.dot}`} />
        {display.label}
      </span>
    </li>
  );
}

// ─── Ask DijiOne tile ─────────────────────────────────────────────────────────
function AskDijiOneTile() {
  return (
    <div className="relative flex flex-col overflow-hidden rounded-2xl border border-dt-orange/20 bg-linear-to-br from-dt-red-deep to-dt-burnt-orange p-5 text-white shadow-sm h-full">
      <div className="absolute -right-4 -top-4 size-24 rounded-full bg-white/5" />
      <div className="absolute -bottom-6 -right-6 size-32 rounded-full bg-white/5" />
      <div className="relative flex flex-col gap-3 h-full">
        <div className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-white/15">
          <Sparkles className="size-4" />
        </div>
        <div className="flex-1">
          <p className="text-sm font-semibold">Ask DijiOne</p>
          <p className="mt-1 text-xs leading-relaxed text-white/75">
            Intelligent platform insights powered by Microsoft Copilot — coming once integration is live.
          </p>
        </div>
        <p className="text-[10px] text-white/40 italic mt-auto">Microsoft Copilot · Coming soon</p>
      </div>
    </div>
  );
}

// ─── Attention items (embedded into Welcome tile) ─────────────────────────────
function AttentionItems({ modules }: { modules: ModuleOut[] }) {
  const talentScope = useTalentScope();
  const talentModule = modules.find((m) => m.key === MODULE_TALENT_FLOW && m.status !== "COMING_SOON");
  const talentSummary = useRuntimeStatus(MODULE_TALENT_FLOW, Boolean(talentModule));

  const items: { key: string; icon: typeof AlertTriangle; text: string }[] = [];

  if (talentModule && talentScope?.isStaff && talentSummary.data) {
    const { pending_requests, interviews_upcoming } = talentSummary.data;
    if (typeof pending_requests === "number" && pending_requests > 0) {
      items.push({
        key: "talent-pending",
        icon: AlertTriangle,
        text: `${pending_requests} talent request${pending_requests === 1 ? "" : "s"} awaiting review`,
      });
    }
    if (typeof interviews_upcoming === "number" && interviews_upcoming > 0) {
      items.push({
        key: "talent-interviews",
        icon: CalendarClock,
        text: `${interviews_upcoming} interview${interviews_upcoming === 1 ? "" : "s"} coming up`,
      });
    }
  }

  if (items.length === 0) return null;
  return (
    <div className="mt-4 flex flex-col gap-1.5">
      {items.map(({ key, icon: Icon, text }) => (
        <div
          key={key}
          className="flex items-center gap-2 rounded-lg bg-dt-cream/70 px-3 py-1.5 text-xs font-medium text-dt-text-primary"
        >
          <Icon className="size-3.5 shrink-0 text-dt-burnt-orange" />
          {text}
        </div>
      ))}
    </div>
  );
}

// ─── Activity feed tile ───────────────────────────────────────────────────────
const RECENT_ACTIVITY_LIMIT = 6;
const RECENT_ACTIVITY_EXPANDED_LIMIT = 20;

// Colour dot per notification source (by related_entity_type prefix)
const ENTITY_COLOUR: Record<string, string> = {
  TALENT:  "bg-blue-500",
  BIRTHDAY: "bg-pink-500",
  ONSITE:  "bg-amber-500",
  ATWORK:  "bg-emerald-500",
  PLATFORM: "bg-dt-orange",
};

function entityDotClass(type: string | null): string {
  if (!type) return "bg-dt-orange";
  const key = Object.keys(ENTITY_COLOUR).find((k) => type.toUpperCase().startsWith(k));
  return key ? ENTITY_COLOUR[key] : "bg-dt-orange";
}

function ActivityTile() {
  const activityQuery = useQuery({ queryKey: ["notifications"], queryFn: () => listNotifications() });
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="flex h-full flex-col rounded-2xl border border-dt-border bg-dt-surface overflow-hidden">
      <div className="flex items-center justify-between gap-2 px-5 py-4 border-b border-dt-border">
        <p className="text-xs font-semibold uppercase tracking-widest text-dt-text-secondary">Recent Activity</p>
        {activityQuery.data && activityQuery.data.length > RECENT_ACTIVITY_LIMIT && (
          <Button variant="ghost" size="sm" onClick={() => setExpanded((v) => !v)}>
            {expanded ? "Show less" : "View all"}
          </Button>
        )}
      </div>
      <div className="flex-1 overflow-y-auto dt-scrollbar">
        {activityQuery.isLoading && <div className="p-4"><LoadingState label="Loading activity…" /></div>}
        {activityQuery.data && activityQuery.data.length === 0 && (
          <div className="p-4">
            <EmptyState title="No recent activity" description="Platform events will appear here." />
          </div>
        )}
        {activityQuery.data && activityQuery.data.length > 0 && (
          <ul>
            {activityQuery.data
              .slice(0, expanded ? RECENT_ACTIVITY_EXPANDED_LIMIT : RECENT_ACTIVITY_LIMIT)
              .map((n) => (
                <li
                  key={n.id}
                  className="flex items-start gap-3 px-5 py-3.5 border-b border-dt-border last:border-0 hover:bg-dt-surface-warm/60 transition-colors"
                >
                  <span className={`mt-2 size-1.5 shrink-0 rounded-full ${entityDotClass(n.related_entity_type)}`} />
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <p className="text-sm font-medium text-dt-text-primary">{n.title}</p>
                      {n.related_entity_type && (
                        <span className="rounded-full bg-dt-cream px-1.5 py-0.5 text-[9px] font-semibold uppercase tracking-wide text-dt-burnt-orange">
                          {n.related_entity_type.replace(/_/g, " ")}
                        </span>
                      )}
                    </div>
                    {n.body && <p className="mt-0.5 text-xs text-dt-text-secondary">{n.body}</p>}
                    <p className="mt-1 text-[10px] text-dt-text-secondary/60">{formatDateTime(n.created_at)}</p>
                  </div>
                </li>
              ))}
          </ul>
        )}
        {activityQuery.isError && (
          <div className="p-4">
            <ErrorState message="Could not load activity." onRetry={() => activityQuery.refetch()} />
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Loading skeleton ─────────────────────────────────────────────────────────
function BentoSkeleton() {
  return (
    <div className="grid animate-pulse grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-12">
      <div className="col-span-1 h-40 rounded-2xl bg-dt-border/40 sm:col-span-2 lg:col-span-8" />
      <div className="col-span-1 h-40 rounded-2xl bg-dt-border/40 lg:col-span-4" />
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className="col-span-1 h-36 rounded-2xl bg-dt-border/40 lg:col-span-3" />
      ))}
      <div className="col-span-1 h-32 rounded-2xl bg-dt-border/40 sm:col-span-2 lg:col-span-8" />
      <div className="col-span-1 h-32 rounded-2xl bg-dt-border/40 lg:col-span-4" />
    </div>
  );
}

// ─── Main home content ────────────────────────────────────────────────────────
function HomeContent() {
  const { user } = useAuth();
  const isPlatformAdmin = usePlatformAdmin();
  const modulesQuery = useQuery({ queryKey: ["modules"], queryFn: listModules });
  const [searchQuery, setSearchQuery] = useState("");

  const firstName = user?.full_name.split(" ")[0] ?? "";

  const sortedModules = modulesQuery.data
    ? [...modulesQuery.data].sort((a, b) => {
        const aCs = a.status === "COMING_SOON" ? 1 : 0;
        const bCs = b.status === "COMING_SOON" ? 1 : 0;
        return aCs - bCs || a.display_order - b.display_order;
      })
    : [];

  const activeModules = sortedModules.filter((m) => m.status !== "COMING_SOON");
  const alertsModule = sortedModules.find((m) => m.key === "alerts");
  const sparkModule = sortedModules.find((m) => m.key === "spark");

  const navItems = [{ label: "DijiOne Home", href: "/", icon: Home, exact: true, external: false }];
  if (isPlatformAdmin) {
    navItems.push({ label: "Administration", href: "/admin", icon: ShieldCheck, exact: false, external: true });
  }

  // Desktop search filters the app tiles
  const filteredActive = activeModules.filter((m) => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return true;
    return m.name.toLowerCase().includes(q) || m.description.toLowerCase().includes(q);
  });

  return (
    <AppShell
      roleContext="platform"
      eyebrow="Dijital Team"
      title="DijiOne"
      topNavTitle="DijiOne Home"
      sections={[{ items: navItems }]}
      collapsible={{ storageKey: "dijione-sidebar-collapsed" }}
      topNavSearch={{ query: searchQuery, onSearch: setSearchQuery }}
      footer={
        <VersionFooter
          appName="DijiOne"
          version={process.env.NEXT_PUBLIC_APP_VERSION ?? "0.0.0"}
          gitSha={process.env.NEXT_PUBLIC_GIT_SHA ?? "dev"}
        />
      }
    >
      {/* Mobile search (TopNav handles desktop) */}
      {modulesQuery.data && (
        <AppSearch
          modules={modulesQuery.data}
          query={searchQuery}
          onQueryChange={setSearchQuery}
          className="sm:hidden mb-4"
        />
      )}

      {/* Loading state */}
      {modulesQuery.isLoading && <BentoSkeleton />}

      {/* Error state */}
      {modulesQuery.isError && (
        <ErrorState
          message="Could not load DijiOne modules."
          onRetry={() => modulesQuery.refetch()}
        />
      )}

      {/* Bento grid — only rendered once modules are available */}
      {modulesQuery.data && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-12">

          {/* ── Welcome tile (8 cols) ─────────────────────────────────────── */}
          <div className="col-span-1 sm:col-span-2 lg:col-span-8">
            <div className="relative flex flex-col overflow-hidden rounded-2xl border border-dt-border bg-dt-surface p-6 md:p-8">
              {/* Subtle warm radial highlight */}
              <div
                className="pointer-events-none absolute -right-16 -top-16 size-64 rounded-full opacity-30"
                style={{ background: "radial-gradient(circle, rgba(242,106,27,0.15) 0%, transparent 70%)" }}
              />
              <div className="relative z-10">
                <p className="text-xs font-semibold uppercase tracking-widest text-dt-text-secondary mb-1">
                  {formattedDate()}
                </p>
                <h1 className="text-2xl font-semibold leading-tight tracking-tight text-dt-text-primary md:text-3xl">
                  {greeting()},{" "}
                  <span className="bg-linear-to-r from-dt-red-deep to-dt-burnt-orange bg-clip-text text-transparent">
                    {firstName}.
                  </span>
                </h1>
                <p className="mt-1.5 text-sm text-dt-text-secondary">
                  Here is what needs your attention today.
                </p>

                {/* Attention items */}
                {modulesQuery.data && <AttentionItems modules={modulesQuery.data} />}

                {/* Stats chips */}
                <div className="mt-5 flex flex-wrap gap-2">
                  {activeModules.length > 0 && (
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-dt-surface-warm border border-dt-border px-3 py-1 text-xs font-medium text-dt-text-secondary">
                      <span className="size-1.5 rounded-full bg-dt-success" />
                      {activeModules.length} app{activeModules.length !== 1 ? "s" : ""} running
                    </span>
                  )}
                  {isPlatformAdmin && (
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-dt-cream border border-dt-border px-3 py-1 text-xs font-medium text-dt-burnt-orange">
                      <ShieldCheck className="size-3" aria-hidden />
                      {user?.platform_role_name ?? "Platform Admin"}
                    </span>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* ── Ask DijiOne tile (4 cols) ─────────────────────────────────── */}
          <div className="col-span-1 lg:col-span-4">
            <AskDijiOneTile />
          </div>

          {/* ── Active app tiles (3 cols each) ───────────────────────────── */}
          {filteredActive.map((m) => (
            <div key={m.key} className="col-span-1 lg:col-span-3">
              <BentoAppTile module={m} />
            </div>
          ))}

          {/* When search filters all apps out */}
          {filteredActive.length === 0 && searchQuery.trim() && (
            <div className="col-span-1 sm:col-span-2 lg:col-span-12">
              <EmptyState
                title="No applications match"
                description={`No app found for "${searchQuery}". Clear the search to see all apps.`}
              />
            </div>
          )}

          {/* ── DijiALERTS featured tile (8 cols) ────────────────────────── */}
          {alertsModule && (
            <div className="col-span-1 sm:col-span-2 lg:col-span-8">
              <AlertsFeatureTile module={alertsModule} />
            </div>
          )}

          {/* ── Platform Health (4 cols) ──────────────────────────────────── */}
          {activeModules.length > 0 && (
            <div className={`col-span-1 ${alertsModule ? "lg:col-span-4" : "sm:col-span-2 lg:col-span-12"}`}>
              <PlatformHealthTile modules={activeModules} />
            </div>
          )}

          {/* ── Activity feed (8 cols) ────────────────────────────────────── */}
          <div className="col-span-1 sm:col-span-2 lg:col-span-8" style={{ minHeight: "24rem" }}>
            <ActivityTile />
          </div>

          {/* ── DijiSpark (4 cols, below activity) ───────────────────────── */}
          {sparkModule ? (
            <div className="col-span-1 lg:col-span-4 flex flex-col gap-4">
              <SparkTile module={sparkModule} />
            </div>
          ) : (
            <div className="col-span-1 lg:col-span-4" />
          )}
        </div>
      )}
    </AppShell>
  );
}

export default function DijiOneHomePage() {
  return (
    <AuthGate>
      <HomeContent />
    </AuthGate>
  );
}
