"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button, Card, FormField, Input, LoadingState, PageHeader, Select } from "@dijione/design-system";
import { Notice, Page, QueryError, RequirePermission } from "@/components/ui";
import { errorMessage, management, type Settings, type WorkMode } from "@/lib/api";
import { ALL_WORK_MODES, WORK_MODE_LABEL } from "@/lib/format";
import { PERM, hasPermission, useAtworkScope } from "@/lib/atwork-scope";
import { BPAccessContent } from "@/app/management/bp/page";

// ─── General Settings ─────────────────────────────────────────────────────────

function Section({ title, description, children }: { title: string; description: string; children: React.ReactNode }) {
  return (
    <Card className="space-y-4 p-5">
      <div><h2 className="text-base font-semibold">{title}</h2><p className="text-sm text-dt-text-secondary">{description}</p></div>
      {children}
    </Card>
  );
}

function SettingsForm({ initial }: { initial: Settings }) {
  const client = useQueryClient();
  const [v, setV] = useState(initial);
  const save = useMutation({ mutationFn: () => management.saveSettings(v), onSuccess: (saved) => { setV(saved); client.invalidateQueries({ queryKey: ["atwork"] }); } });
  const toggle = (m: WorkMode) => setV({ ...v, enabled_work_modes: v.enabled_work_modes.includes(m) ? v.enabled_work_modes.filter((x) => x !== m) : [...v.enabled_work_modes, m] });
  return (
    <form onSubmit={(e) => { e.preventDefault(); if (!save.isPending) save.mutate(); }}>
      {save.isError && <Notice tone="error">{errorMessage(save.error)}</Notice>}
      {save.isSuccess && <Notice tone="success">Settings saved.</Notice>}
      <div className="grid gap-6 lg:grid-cols-2">
        <Section title="Attendance" description="How people record their working time.">
          <fieldset><legend className="text-sm font-medium">Enabled work modes</legend><div className="mt-2 space-y-1">{ALL_WORK_MODES.map((m) => <label key={m} className="flex items-center gap-2 text-sm"><input type="checkbox" className="accent-dt-orange" checked={v.enabled_work_modes.includes(m)} onChange={() => toggle(m)} />{WORK_MODE_LABEL[m]}</label>)}</div>
            {v.enabled_work_modes.length === 0 && <p className="mt-1 text-xs text-dt-danger">Choose at least one work mode.</p>}</fieldset>
          <FormField label="Missed check-out threshold (hours)" htmlFor="threshold" hint="Sessions open longer are flagged. Nobody is checked out automatically." required><Input id="threshold" type="number" min={1} max={72} value={v.missed_checkout_hours} onChange={(e) => setV({ ...v, missed_checkout_hours: Number(e.target.value) })} /></FormField>
        </Section>
        <Section title="Schedules and lateness" description="Applies to shifts that have not started yet.">
          <FormField label="Late check-in grace period (minutes)" htmlFor="grace" hint="A check-in this many minutes after the scheduled start is still on time; later is late." required><Input id="grace" type="number" min={0} max={60} value={v.grace_minutes ?? 5} onChange={(e) => setV({ ...v, grace_minutes: Number(e.target.value) })} /></FormField>
        </Section>
        <Section title="Time and display" description="How times and dates appear across DijiAtWork.">
          <FormField label="Business time zone" htmlFor="tz" hint="An IANA name, such as Asia/Colombo. Daily totals and reports use this zone." required><Input id="tz" value={v.business_time_zone} onChange={(e) => setV({ ...v, business_time_zone: e.target.value })} /></FormField>
          <FormField label="Time format" htmlFor="format"><Select id="format" value={v.time_format} onChange={(e) => setV({ ...v, time_format: e.target.value as Settings["time_format"] })}><option value="24h">24-hour</option><option value="12h">12-hour</option></Select></FormField>
        </Section>
        <Section title="History" description="What people see when they open their history.">
          <FormField label="Default history range (days)" htmlFor="days" required><Input id="days" type="number" min={7} max={90} value={v.default_history_days} onChange={(e) => setV({ ...v, default_history_days: Number(e.target.value) })} /></FormField>
        </Section>
      </div>
      <div className="mt-6 flex justify-end"><Button type="submit" loading={save.isPending} disabled={v.enabled_work_modes.length === 0}>Save settings</Button></div>
    </form>
  );
}

function GeneralSettingsTab() {
  const query = useQuery({ queryKey: ["atwork", "settings"], queryFn: management.settings });
  if (query.isLoading) return <LoadingState />;
  if (!query.data) return <QueryError error={query.error} retry={() => query.refetch()} />;
  return <SettingsForm key={query.data.version} initial={query.data} />;
}

// ─── Tabs ─────────────────────────────────────────────────────────────────────

type Tab = "general" | "access";

const TABS: { id: Tab; label: string }[] = [
  { id: "general", label: "General Settings" },
  { id: "access", label: "Access Management" },
];

function TabBar({ tabs, active, onChange }: { tabs: { id: Tab; label: string }[]; active: Tab; onChange: (t: Tab) => void }) {
  const base = "px-4 py-2 text-sm font-medium border-b-2 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-dt-orange";
  function onKey(e: React.KeyboardEvent, i: number) {
    if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
    const next = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
    onChange(next.id);
    document.getElementById(`tab-${next.id}`)?.focus();
  }
  return (
    <div role="tablist" aria-label="Settings sections" className="mb-6 flex border-b border-dt-border">
      {tabs.map((t, i) => (
        <button key={t.id} id={`tab-${t.id}`} type="button" role="tab" aria-selected={active === t.id} aria-controls={`panel-${t.id}`}
          tabIndex={active === t.id ? 0 : -1} onKeyDown={(e) => onKey(e, i)} onClick={() => onChange(t.id)}
          className={`${base} ${active === t.id ? "border-dt-orange text-dt-orange" : "border-transparent text-dt-text-secondary hover:text-dt-text-primary"}`}>
          {t.label}
        </button>
      ))}
    </div>
  );
}

// ─── Main page ────────────────────────────────────────────────────────────────

function SettingsScreen() {
  const [tab, setTab] = useState<Tab>("general");
  const { scope } = useAtworkScope();
  // Visibility only; the access API still enforces atwork.access.manage on every call.
  const canAccess = hasPermission(scope, PERM.ACCESS_MANAGE);
  const tabs = canAccess ? TABS : TABS.filter((t) => t.id !== "access");
  const current = canAccess ? tab : "general";
  return (
    <>
      <PageHeader title="Settings" description="DijiAtWork operational policy and access management." />
      <TabBar tabs={tabs} active={current} onChange={setTab} />
      <div role="tabpanel" id={`panel-${current}`} aria-labelledby={`tab-${current}`}>
        {current === "general" && <GeneralSettingsTab />}
        {current === "access" && (
          <RequirePermission permission={PERM.ACCESS_MANAGE} title="Access administration required">
            <BPAccessContent />
          </RequirePermission>
        )}
      </div>
      {!canAccess && (
        <p className="mt-6 text-sm text-dt-text-secondary">
          Access Management is available to DijiAtWork Application Administrators. A DijiOne Super Admin can appoint one in Central Admin → Applications → DijiAtWork.
        </p>
      )}
    </>
  );
}

export default function SettingsPage() {
  return (
    <Page>
      <RequirePermission permission={[PERM.MANAGEMENT, PERM.SETTINGS]} title="Settings access required">
        <SettingsScreen />
      </RequirePermission>
    </Page>
  );
}

