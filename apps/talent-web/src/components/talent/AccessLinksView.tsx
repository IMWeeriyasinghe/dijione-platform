"use client";

import {
  Button,
  Card,
  EmptyState,
  ErrorState,
  FormField,
  Input,
  LoadingState,
  PageHeader,
  Select,
  StatusBadge,
  Table,
  Td,
  Th,
  Thead,
  Tr,
} from "@dijione/design-system";
import type { MagicLinkGrantCreatedOut } from "@dijione/contracts";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, ArrowUpDown, Link2, Search, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Modal } from "./Modal";
import { TalentPagination } from "./TalentPagination";
import { ViewAsClientLink } from "./ViewAsClientLink";
import {
  copyMagicLinkGrant,
  createMagicLinkGrant,
  extendMagicLinkGrant,
  listClientPortfolios,
  pageMagicLinkGrants,
  type GrantPageParams,
  regenerateMagicLinkGrant,
  revokeMagicLinkGrant,
  ApiError,
} from "@/lib/api";

const MIN_EXPIRY_DAYS = 1;
const MAX_EXPIRY_DAYS = 90;
const DEFAULT_EXPIRY_DAYS = 14;
// In-session-only recall of the last generated link (plan §H4 option E) —
// never a server-side store of the raw token. Cleared on Dismiss or when
// the tab/session ends.
const SESSION_KEY = "talentflow.freshAccessLink";

function fmt(value: string | null): string {
  if (!value) return "—";
  return new Date(value).toLocaleDateString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

function dateInputValue(daysFromNow: number): string {
  const d = new Date();
  d.setDate(d.getDate() + daysFromNow);
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, "0");
  const day = String(d.getDate()).padStart(2, "0");
  return `${y}-${m}-${day}`;
}

export function endOfDayIso(dateStr: string): string {
  return new Date(`${dateStr}T23:59:59`).toISOString();
}

export function minSelectableDate(): string {
  return dateInputValue(MIN_EXPIRY_DAYS + 1);
}

export function maxSelectableDate(): string {
  return dateInputValue(MAX_EXPIRY_DAYS - 2);
}

function daysUntil(iso: string): number {
  return Math.ceil((new Date(iso).getTime() - Date.now()) / 86_400_000);
}

function ExpiryHint({ status, expiresAt }: { status: string; expiresAt: string }) {
  if (status !== "ACTIVE") return <span>{fmt(expiresAt)}</span>;
  const days = daysUntil(expiresAt);
  const label = days <= 0 ? "today" : days === 1 ? "in 1 day" : `in ${days} days`;
  return (
    <div>
      <div>{fmt(expiresAt)}</div>
      <div className={days <= 3 ? "text-xs font-medium text-dt-warning" : "text-xs text-dt-text-secondary"}>
        {label}
      </div>
    </div>
  );
}

function OneTimeLinkPanel({
  grant,
  onDismiss,
}: {
  grant: MagicLinkGrantCreatedOut;
  onDismiss: () => void;
}) {
  const [copied, setCopied] = useState(false);
  return (
    <Card className="mb-6 border-dt-orange/40 bg-dt-surface-warm p-5">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <h3 className="text-sm font-semibold text-dt-text-primary">
            Access link for {grant.client_name}
          </h3>
          <p className="mt-1 text-xs text-dt-warning">
            Shown once here. You can copy it now or use the Copy link action from the table later.
          </p>
          <p className="mt-2 text-sm text-dt-text-primary">
            Verification codes go only to <strong className="break-all">{grant.contact_email}</strong>. Check this
            address is spelled correctly before sending the link — if it is wrong, the client cannot sign in.
          </p>
          <code className="mt-2 block break-all rounded-md bg-dt-surface px-3 py-2 text-xs text-dt-text-primary">
            {grant.access_url}
          </code>
        </div>
        <div className="flex shrink-0 flex-col gap-2">
          <Button
            size="sm"
            onClick={() => {
              void navigator.clipboard?.writeText(grant.access_url);
              setCopied(true);
              setTimeout(() => setCopied(false), 3000);
            }}
          >
            {copied ? "Copied" : "Copy link"}
          </Button>
          <Button size="sm" variant="ghost" onClick={onDismiss}>
            Dismiss
          </Button>
        </div>
      </div>
    </Card>
  );
}

const GRANT_PAGE_SIZES = [10, 20, 50, 100] as const;
const EXPIRING_SOON_DAYS = 7;
type SortKey = "client" | "contact" | "status" | "expires_at" | "issued_at" | "redeemed_at" | "last_used_at" | "use_count";
type GrantFilters = {
  clientId: number | null;
  status: "" | "ACTIVE" | "EXPIRED" | "REVOKED";
  redeemed: "" | "yes" | "no";
  expiringSoon: boolean;
  expiresFrom: string;
  expiresTo: string;
};
const EMPTY_FILTERS: GrantFilters = {
  clientId: null,
  status: "",
  redeemed: "",
  expiringSoon: false,
  expiresFrom: "",
  expiresTo: "",
};

function SortableTh({
  label,
  active,
  dir,
  onClick,
}: {
  label: string;
  active: boolean;
  dir: "asc" | "desc";
  onClick: () => void;
}) {
  const Icon = !active ? ArrowUpDown : dir === "asc" ? ArrowUp : ArrowDown;
  return (
    <Th aria-sort={active ? (dir === "asc" ? "ascending" : "descending") : "none"}>
      <button
        type="button"
        onClick={onClick}
        className="inline-flex items-center gap-1 rounded focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-dt-orange"
      >
        {label}
        <Icon className={`h-3.5 w-3.5 ${active ? "text-dt-orange" : "opacity-40"}`} aria-hidden />
      </button>
    </Th>
  );
}

export function AccessLinksView() {
  const qc = useQueryClient();
  const [clientId, setClientId] = useState<number | null>(null);
  const [contactName, setContactName] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [expiryDate, setExpiryDate] = useState(() => dateInputValue(DEFAULT_EXPIRY_DAYS));
  const [freshLink, setFreshLink] = useState<MagicLinkGrantCreatedOut | null>(() => {
    if (typeof window === "undefined") return null;
    try {
      const raw = sessionStorage.getItem(SESSION_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  });
  const [extendingId, setExtendingId] = useState<string | null>(null);
  const [extendDate, setExtendDate] = useState("");
  type CopyState =
    | { kind: "copying" }
    | { kind: "copied" }
    | { kind: "manual"; url: string }
    | { kind: "error"; message: string };
  const [copyState, setCopyState] = useState<Record<string, CopyState | undefined>>({});
  const [remediatingId, setRemediatingId] = useState<string | null>(null);
  const [remediationEmail, setRemediationEmail] = useState("");

  function rememberFreshLink(grant: MagicLinkGrantCreatedOut | null) {
    setFreshLink(grant);
    try {
      if (grant) sessionStorage.setItem(SESSION_KEY, JSON.stringify(grant));
      else sessionStorage.removeItem(SESSION_KEY);
    } catch {
      /* best-effort only */
    }
  }

  const clients = useQuery({ queryKey: ["client-portfolios"], queryFn: listClientPortfolios });
  const [generateOpen, setGenerateOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [debounced, setDebounced] = useState("");
  const [filters, setFiltersRaw] = useState<GrantFilters>(EMPTY_FILTERS);
  const [sort, setSort] = useState<{ key: SortKey; dir: "asc" | "desc" }>({ key: "issued_at", dir: "desc" });
  const [requestedPage, setPage] = useState(1);
  const [pageSize, setPageSizeRaw] = useState<number>(GRANT_PAGE_SIZES[0]);

  // Any change to what is being looked at returns to page 1.
  const setFilters: typeof setFiltersRaw = (next) => {
    setFiltersRaw(next);
    setPage(1);
  };
  const setPageSize = (size: number) => {
    setPageSizeRaw(size);
    setPage(1);
  };
  useEffect(() => {
    const t = setTimeout(() => {
      setDebounced((prev) => {
        const next = search.trim();
        if (next !== prev) setPage(1);
        return next;
      });
    }, 300);
    return () => clearTimeout(t);
  }, [search]);
  const [lastTotalPages, setLastTotalPages] = useState(1);
  // A record-count change (e.g. the last row on the last page revoked) can
  // leave the requested page past the end; read the last real page instead.
  const page = Math.min(requestedPage, lastTotalPages);

  const params: GrantPageParams = {
    page,
    page_size: pageSize,
    q: debounced || undefined,
    client_id: filters.clientId ?? undefined,
    status: filters.status || undefined,
    expiring_within_days: filters.expiringSoon ? EXPIRING_SOON_DAYS : undefined,
    redeemed: filters.redeemed === "" ? undefined : filters.redeemed === "yes",
    expires_from: filters.expiresFrom ? new Date(`${filters.expiresFrom}T00:00:00`).toISOString() : undefined,
    expires_to: filters.expiresTo ? endOfDayIso(filters.expiresTo) : undefined,
    sort: sort.key,
    direction: sort.dir,
  };
  const grants = useQuery({
    queryKey: ["magic-link-grants", "page", params],
    queryFn: () => pageMagicLinkGrants(params),
    placeholderData: (prev) => prev,
  });
  if (grants.data && grants.data.total_pages !== lastTotalPages) setLastTotalPages(grants.data.total_pages);

  const filtersActive =
    debounced !== "" || JSON.stringify(filters) !== JSON.stringify(EMPTY_FILTERS);
  function clearFilters() {
    setSearch("");
    setDebounced("");
    setFilters(EMPTY_FILTERS);
  }
  function toggleSort(key: SortKey) {
    setPage(1);
    setSort((s) => (s.key === key ? { key, dir: s.dir === "asc" ? "desc" : "asc" } : { key, dir: key === "client" || key === "contact" ? "asc" : "desc" }));
  }
  const sortTh = (key: SortKey, label: string) => (
    <SortableTh label={label} active={sort.key === key} dir={sort.dir} onClick={() => toggleSort(key)} />
  );

  const invalidate = () => qc.invalidateQueries({ queryKey: ["magic-link-grants"] });

  const create = useMutation({
    mutationFn: () =>
      createMagicLinkGrant({
        client_id: clientId as number,
        contact_name: contactName.trim() || undefined,
        contact_email: contactEmail.trim(),
        expires_at: endOfDayIso(expiryDate),
      }),
    onSuccess: (grant) => {
      rememberFreshLink(grant);
      setContactName("");
      setContactEmail("");
      setExpiryDate(dateInputValue(DEFAULT_EXPIRY_DAYS));
      setGenerateOpen(false);
      invalidate();
    },
  });

  const revoke = useMutation({
    mutationFn: (publicId: string) => revokeMagicLinkGrant(publicId),
    onSuccess: invalidate,
  });

  const regenerate = useMutation({
    mutationFn: ({ publicId, contactEmail }: { publicId: string; contactEmail?: string }) =>
      regenerateMagicLinkGrant(publicId, contactEmail ? { contact_email: contactEmail } : undefined),
    onSuccess: (grant) => {
      rememberFreshLink(grant);
      setRemediatingId(null);
      setRemediationEmail("");
      invalidate();
    },
  });

  const extend = useMutation({
    mutationFn: ({ publicId, expiresAt }: { publicId: string; expiresAt: string }) =>
      extendMagicLinkGrant(publicId, expiresAt),
    onSuccess: () => {
      setExtendingId(null);
      invalidate();
    },
  });

  async function handleCopyLink(publicId: string) {
    const set = (state: CopyState | undefined) => setCopyState((s) => ({ ...s, [publicId]: state }));
    set({ kind: "copying" });
    let url: string;
    try {
      url = (await copyMagicLinkGrant(publicId)).access_url;
    } catch (err: unknown) {
      const status = err instanceof ApiError ? err.status : 0;
      set({
        kind: "error",
        message:
          status === 409
            ? "This link can't be copied — it has expired, been revoked, or was issued before Copy link existed. Regenerate it."
            : status === 404 || status === 403
              ? "You don't have access to this link."
              : "Couldn't retrieve the link. Try again.",
      });
      return;
    }
    try {
      if (!navigator.clipboard) throw new Error("clipboard unavailable");
      await navigator.clipboard.writeText(url);
      set({ kind: "copied" });
      setTimeout(() => set(undefined), 3000);
    } catch {
      set({ kind: "manual", url });
    }
  }

  const isEmailValid = (e: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e);

  return (
    <div>
      <PageHeader
        title="Client Access Links"
        description="Secure magic links that open the read-only Client Talent Review Workspace. Every visit requires a 6-digit code emailed to the registered contact. Revoke at any time."
        action={
          <Button onClick={() => setGenerateOpen(true)}>
            <Link2 className="mr-1.5 h-4 w-4" aria-hidden />
            Generate access link
          </Button>
        }
      />

      {freshLink && (
        <OneTimeLinkPanel grant={freshLink} onDismiss={() => rememberFreshLink(null)} />
      )}

      <Modal open={generateOpen} onClose={() => setGenerateOpen(false)} title="Generate a client access link">
        <p className="text-sm text-dt-text-secondary">
          One link per client contact. The contact email is required: the verification code is only
          ever sent there, and the recipient cannot change it. Expiry defaults to {DEFAULT_EXPIRY_DAYS} days and can be
          set anywhere from {MIN_EXPIRY_DAYS} to {MAX_EXPIRY_DAYS} days.
        </p>

        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <FormField label="Client" htmlFor="al-client" required>
              <Select
                id="al-client"
                value={clientId ?? ""}
                onChange={(e) => setClientId(Number(e.target.value) || null)}
              >
                <option value="">Choose client…</option>
                {(clients.data ?? []).map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </Select>
            </FormField>
          </div>
          <FormField label="Contact name" htmlFor="al-name" hint="For your records">
            <Input
              id="al-name"
              value={contactName}
              onChange={(e) => setContactName(e.target.value)}
              placeholder="e.g. Priya Menon"
            />
          </FormField>
          <FormField
            label="Contact email"
            htmlFor="al-email"
            required
            hint="OTP verification codes are sent here"
          >
            <Input
              id="al-email"
              type="email"
              value={contactEmail}
              onChange={(e) => setContactEmail(e.target.value)}
              placeholder="name@client.com"
            />
          </FormField>
          <FormField label="Expires on" htmlFor="al-expiry">
            <Input
              id="al-expiry"
              type="date"
              value={expiryDate}
              min={minSelectableDate()}
              max={maxSelectableDate()}
              onChange={(e) => e.target.value && setExpiryDate(e.target.value)}
            />
          </FormField>
        </div>

        <div className="mt-5 flex items-center justify-end gap-3">
          {create.isError && (
            <p className="text-xs text-dt-danger">
              Could not generate a link. Check the client selection and email address, then try again.
            </p>
          )}
          <Button
            disabled={!clientId || !isEmailValid(contactEmail) || create.isPending}
            onClick={() => create.mutate()}
          >
            {create.isPending ? "Generating…" : "Generate access link"}
          </Button>
        </div>
      </Modal>

      <Card className="mb-4 p-4">
        <div className="flex flex-col gap-3">
          <div className="flex flex-col gap-3 md:flex-row md:items-center">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-dt-text-secondary" aria-hidden />
              <Input
                aria-label="Search access links"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search client, contact, email or link reference"
                className="pl-9"
              />
            </div>
            <Select
              aria-label="Filter by client"
              value={filters.clientId ?? ""}
              onChange={(e) => setFilters((f) => ({ ...f, clientId: Number(e.target.value) || null }))}
              className="md:w-48"
            >
              <option value="">All clients</option>
              {(clients.data ?? []).map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </Select>
            <Select
              aria-label="Filter by status"
              value={filters.status}
              onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value as GrantFilters["status"] }))}
              className="md:w-40"
            >
              <option value="">All statuses</option>
              <option value="ACTIVE">Active</option>
              <option value="EXPIRED">Expired</option>
              <option value="REVOKED">Revoked</option>
            </Select>
            <Select
              aria-label="Filter by redemption"
              value={filters.redeemed}
              onChange={(e) => setFilters((f) => ({ ...f, redeemed: e.target.value as GrantFilters["redeemed"] }))}
              className="md:w-44"
            >
              <option value="">Redeemed or not</option>
              <option value="yes">Redeemed</option>
              <option value="no">Not redeemed</option>
            </Select>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <label className="inline-flex items-center gap-2 text-dt-text-primary">
              <input
                type="checkbox"
                checked={filters.expiringSoon}
                onChange={(e) => setFilters((f) => ({ ...f, expiringSoon: e.target.checked }))}
                className="h-4 w-4 accent-dt-orange"
              />
              Expiring within {EXPIRING_SOON_DAYS} days
            </label>
            <span className="text-dt-text-secondary">Expires between</span>
            <Input
              type="date"
              aria-label="Expires from"
              value={filters.expiresFrom}
              onChange={(e) => setFilters((f) => ({ ...f, expiresFrom: e.target.value }))}
              className="w-40 py-1.5"
            />
            <span className="text-dt-text-secondary">and</span>
            <Input
              type="date"
              aria-label="Expires to"
              value={filters.expiresTo}
              onChange={(e) => setFilters((f) => ({ ...f, expiresTo: e.target.value }))}
              className="w-40 py-1.5"
            />
            {filtersActive && (
              <Button size="sm" variant="ghost" onClick={clearFilters}>
                <X className="mr-1 h-3.5 w-3.5" aria-hidden />
                Clear filters
              </Button>
            )}
          </div>
        </div>
      </Card>

      {grants.isLoading ? (
        <LoadingState label="Loading access links…" />
      ) : grants.isError || !grants.data ? (
        <ErrorState onRetry={() => grants.refetch()} />
      ) : grants.data.total === 0 ? (
        filtersActive ? (
          <EmptyState
            title="No access links match"
            description="Try a different search or clear the filters."
            action={<Button variant="secondary" onClick={clearFilters}>Clear filters</Button>}
          />
        ) : (
          <EmptyState
            title="No access links yet"
            description="Use Generate access link to give a client read-only visibility into their engagement."
          />
        )
      ) : (
        <Card className="overflow-hidden p-0">
        <div className="overflow-x-auto" aria-busy={grants.isFetching}>
          <Table>
            <Thead>
              <Tr>
                {sortTh("client", "Client")}
                {sortTh("contact", "Contact")}
                <Th>Link</Th>
                {sortTh("status", "Status")}
                {sortTh("expires_at", "Expires")}
                {sortTh("redeemed_at", "Redeemed")}
                {sortTh("last_used_at", "Last used")}
                {sortTh("use_count", "Uses")}
                <Th>Actions</Th>
              </Tr>
            </Thead>
            <tbody>
              {grants.data.items.map((g) => {
                const cs = copyState[g.public_id];
                return (
                  <Tr key={g.public_id}>
                    <Td className="min-w-[8rem]">
                      <div className="font-medium text-dt-text-primary">{g.client_name}</div>
                      <div className="text-xs text-dt-text-secondary">Issued {fmt(g.issued_at)}</div>
                    </Td>
                    <Td>
                      {g.contact_name || g.contact_email ? (
                        <div className="text-sm">
                          <div>{g.contact_name || "—"}</div>
                          <div className="text-xs text-dt-text-secondary">{g.contact_email}</div>
                        </div>
                      ) : (
                        "—"
                      )}
                      {g.needs_remediation && (
                        <div className="mt-1 inline-flex items-center gap-1 rounded bg-red-50 px-1.5 py-0.5 text-xs font-medium text-red-700">
                          ⚠ No email — regenerate required
                        </div>
                      )}
                    </Td>
                    <Td>
                      <code className="text-xs text-dt-text-secondary">{g.token_prefix}…</code>
                    </Td>
                    <Td>
                      <StatusBadge status={g.status} />
                    </Td>
                    <Td>
                      <ExpiryHint status={g.status} expiresAt={g.expires_at} />
                    </Td>
                    <Td>{fmt(g.redeemed_at)}</Td>
                    <Td>{fmt(g.last_used_at)}</Td>
                    <Td>{g.use_count}</Td>
                    <Td>
                      {g.status === "REVOKED" ? (
                        <div className="flex flex-col items-start gap-1.5">
                          <span className="text-xs text-dt-text-secondary">Revoked {fmt(g.revoked_at)}</span>
                          <ViewAsClientLink
                            kind="grant"
                            previewRef={g.public_id}
                            from="/access-links"
                            clientName={g.client_name}
                          />
                        </div>
                      ) : extendingId === g.public_id ? (
                        <div className="flex items-center gap-2">
                          <Input
                            type="date"
                            value={extendDate}
                            min={minSelectableDate()}
                            max={maxSelectableDate()}
                            onChange={(e) => setExtendDate(e.target.value)}
                            className="w-36 py-1.5 text-xs"
                          />
                          <Button
                            size="sm"
                            disabled={!extendDate || extend.isPending}
                            onClick={() =>
                              extendDate &&
                              extend.mutate({ publicId: g.public_id, expiresAt: endOfDayIso(extendDate) })
                            }
                          >
                            Save
                          </Button>
                          <Button size="sm" variant="ghost" onClick={() => setExtendingId(null)}>
                            Cancel
                          </Button>
                        </div>
                      ) : (
                        <div className="flex w-[14.5rem] flex-col gap-1.5">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={!g.has_recoverable_token || g.status !== "ACTIVE" || cs?.kind === "copying"}
                              title={
                                g.status !== "ACTIVE"
                                  ? "Expired links can't be copied — extend or regenerate it"
                                  : !g.has_recoverable_token
                                    ? "Issued before Copy link existed — regenerate to enable copying"
                                    : undefined
                              }
                              onClick={() => void handleCopyLink(g.public_id)}
                            >
                              {cs?.kind === "copied" ? "Copied" : cs?.kind === "copying" ? "Copying…" : "Copy link"}
                            </Button>
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={g.needs_remediation}
                              title={g.needs_remediation ? "Regenerate with the recipient's email first" : undefined}
                              onClick={() => {
                                setExtendingId(g.public_id);
                                setExtendDate(dateInputValue(DEFAULT_EXPIRY_DAYS));
                              }}
                            >
                              Extend
                            </Button>
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={regenerate.isPending}
                              onClick={() =>
                                g.needs_remediation
                                  ? setRemediatingId(g.public_id)
                                  : regenerate.mutate({ publicId: g.public_id })
                              }
                            >
                              Regenerate
                            </Button>
                            <ViewAsClientLink
                              kind="grant"
                              previewRef={g.public_id}
                              from="/access-links"
                              clientName={g.client_name}
                              compact
                            />
                            <Button
                              size="sm"
                              variant="ghost"
                              disabled={revoke.isPending}
                              onClick={() => revoke.mutate(g.public_id)}
                              className="text-dt-danger hover:bg-red-50"
                            >
                              Revoke
                            </Button>
                          </div>
                          {cs?.kind === "copied" && (
                            <p className="text-xs text-dt-success" role="status">
                              Link copied to the clipboard.
                            </p>
                          )}
                          {cs?.kind === "manual" && (
                            <div className="flex flex-col gap-1">
                              <p className="text-xs text-dt-text-secondary" role="status">
                                Your browser blocked clipboard access. Select and copy the link:
                              </p>
                              <Input
                                readOnly
                                value={cs.url}
                                onFocus={(e) => e.currentTarget.select()}
                                aria-label="Access link"
                                className="py-1 text-xs"
                              />
                            </div>
                          )}
                          {cs?.kind === "error" && (
                            <p className="text-xs text-dt-danger" role="alert">
                              {cs.message}
                            </p>
                          )}
                          {g.status === "ACTIVE" && !g.has_recoverable_token && !g.needs_remediation && (
                            <p className="text-xs text-dt-text-secondary">
                              Issued before Copy link existed — regenerate to enable copying.
                            </p>
                          )}
                          {remediatingId === g.public_id && (
                            <form
                              className="flex flex-col gap-1.5"
                              onSubmit={(e) => {
                                e.preventDefault();
                                if (isEmailValid(remediationEmail.trim())) {
                                  regenerate.mutate({ publicId: g.public_id, contactEmail: remediationEmail.trim() });
                                }
                              }}
                            >
                              <p className="text-xs text-dt-text-secondary">
                                This link has no registered recipient. Enter the client contact&apos;s email — the
                                verification code will only ever be sent there.
                              </p>
                              <div className="flex items-center gap-2">
                                <Input
                                  type="email"
                                  required
                                  value={remediationEmail}
                                  onChange={(e) => setRemediationEmail(e.target.value)}
                                  placeholder="name@client.com"
                                  aria-label="Recipient email"
                                  className="w-52 py-1.5 text-xs"
                                />
                                <Button
                                  size="sm"
                                  type="submit"
                                  disabled={!isEmailValid(remediationEmail.trim()) || regenerate.isPending}
                                >
                                  Reissue
                                </Button>
                                <Button size="sm" variant="ghost" type="button" onClick={() => setRemediatingId(null)}>
                                  Cancel
                                </Button>
                              </div>
                            </form>
                          )}
                        </div>
                      )}
                    </Td>
                  </Tr>
                );
              })}
            </tbody>
          </Table>
        </div>
        <div className="border-t border-dt-border px-4 py-3">
          <TalentPagination
            page={grants.data.page}
            pageSize={pageSize}
            pageSizes={GRANT_PAGE_SIZES}
            total={grants.data.total}
            totalPages={grants.data.total_pages}
            onPageChange={setPage}
            onPageSizeChange={setPageSize}
            noun={["access link", "access links"]}
          />
        </div>
        </Card>
      )}
    </div>
  );
}
