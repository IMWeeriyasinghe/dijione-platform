"use client";

import { useQuery } from "@tanstack/react-query";
import { Building2, LayoutGrid, Search, TableIcon, X } from "lucide-react";
import Link from "next/link";
import { useMemo, useState } from "react";
import { TalentPagination } from "@/components/talent/TalentPagination";
import { ViewAsClientLink } from "@/components/talent/ViewAsClientLink";
import { listClientPortfolios } from "@/lib/api";
import type { ClientPortfolioOut } from "@dijione/contracts";
import { Button, Input, PageHeader, Select } from "@dijione/design-system";
import { Table, Thead, Th, Tr, Td } from "@dijione/design-system";
import { Card } from "@dijione/design-system";
import { StatusBadge } from "@dijione/design-system";
import { EmptyState, ErrorState, LoadingState } from "@dijione/design-system";
import { formatDate } from "@dijione/design-system";

// Industry / Account Manager are intentionally not shown: ClientOut still
// carries them (real, nullable columns), but nothing in this codebase
// populates them for the real DTC-verified client set yet — every row
// would just render "—". Bring the columns back once a real source
// exists rather than showing an always-empty field.

function ClientCard({ c }: { c: ClientPortfolioOut }) {
  return (
    <Card className="relative flex h-full flex-col gap-3 p-5 transition hover:-translate-y-0.5 hover:shadow-md">
      {/* Stretched-link pattern: the whole card is clickable to the client
          detail page, while the two stat links below remain independently
          clickable (they sit above this overlay in stacking order) — no
          invalid nested <a> elements. */}
      <Link href={`/clients/${c.id}`} className="absolute inset-0 z-0" aria-label={c.name} />

      <div className="relative z-10 flex items-start justify-between gap-3">
        <p className="text-base font-semibold text-dt-text-primary">{c.name}</p>
        <StatusBadge status={c.status} />
      </div>

      <div className="relative z-10 flex flex-wrap items-center gap-x-1.5 gap-y-1 text-sm text-dt-text-secondary">
        <Link
          href={`/requests?client_id=${c.id}`}
          className="font-medium text-dt-text-primary hover:text-dt-burnt-orange hover:underline"
        >
          {c.total_requests} request{c.total_requests === 1 ? "" : "s"}
        </Link>
        <span>·</span>
        <Link
          href={`/requests?client_id=${c.id}&status=active`}
          className="font-medium text-dt-text-primary hover:text-dt-burnt-orange hover:underline"
        >
          {c.active_requests} active
        </Link>
      </div>

      {/* Not a link: no view currently supports filtering applications by
          (client + client-visible) without a backend addition — showing
          the real number beats linking somewhere misleading. */}
      <p className="relative z-10 text-sm text-dt-text-secondary">
        <span className="font-medium text-dt-text-primary">{c.client_visible_count}</span> shared with client
        {c.active_application_count > 0 && (
          <span className="text-dt-text-secondary"> · {c.active_application_count} in active pipeline</span>
        )}
      </p>

      <div className="relative z-10 mt-auto flex items-center justify-between gap-2">
        <p className="text-xs text-dt-text-secondary">
          {c.latest_request_at ? `Latest request: ${formatDate(c.latest_request_at)}` : "No requests yet"}
        </p>
        <ViewAsClientLink kind="client" previewRef={c.id} from="/clients" clientName={c.name} />
      </div>
    </Card>
  );
}

const CARD_SIZES = [12, 24, 48, 96] as const;
const TABLE_SIZES = [20, 50, 100] as const;
type SortKey = "name" | "total_requests" | "active_requests" | "client_visible_count" | "latest_request_at";
const SORTS: { key: SortKey; label: string }[] = [
  { key: "name", label: "Name (A–Z)" },
  { key: "active_requests", label: "Most active requests" },
  { key: "total_requests", label: "Most requests" },
  { key: "client_visible_count", label: "Most shared candidates" },
  { key: "latest_request_at", label: "Latest request" },
];

/** Search, status filter and deterministic sort over the full authorised list. */
function filterAndSortClients(
  rows: ClientPortfolioOut[],
  q: string,
  status: string,
  sort: SortKey,
): ClientPortfolioOut[] {
  const term = q.trim().toLowerCase();
  const out = rows.filter(
    (c) => (!term || c.name.toLowerCase().includes(term)) && (!status || c.status === status),
  );
  return out.sort((a, b) => {
    if (sort === "name") return a.name.localeCompare(b.name) || a.id - b.id;
    if (sort === "latest_request_at") {
      return (b.latest_request_at ?? "").localeCompare(a.latest_request_at ?? "") || a.name.localeCompare(b.name);
    }
    return b[sort] - a[sort] || a.name.localeCompare(b.name) || a.id - b.id;
  });
}

export default function ClientPortfoliosPage() {
  const [view, setViewRaw] = useState<"cards" | "table">("cards");
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [sort, setSort] = useState<SortKey>("name");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState<number>(CARD_SIZES[0]);
  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ["client-portfolios"],
    queryFn: listClientPortfolios,
  });

  const setView = (v: "cards" | "table") => {
    setViewRaw(v);
    setPageSize(v === "cards" ? CARD_SIZES[0] : TABLE_SIZES[0]);
    setPage(1);
  };
  const statuses = useMemo(() => [...new Set((data ?? []).map((c) => c.status))].sort(), [data]);
  const filtered = useMemo(() => filterAndSortClients(data ?? [], q, status, sort), [data, q, status, sort]);
  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const current = Math.min(page, totalPages);
  const rows = filtered.slice((current - 1) * pageSize, current * pageSize);
  const filtering = q.trim() !== "" || status !== "";

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <PageHeader title="Client Portfolios" description="Every Dijital Team client tracked in DijiTalentFlow." />
        <div className="flex gap-1 rounded-lg border border-dt-border bg-dt-surface p-1" role="group" aria-label="Layout">
          <button
            type="button"
            onClick={() => setView("cards")}
            aria-pressed={view === "cards"}
            className={`flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium ${
              view === "cards" ? "bg-dt-surface-warm text-dt-burnt-orange" : "text-dt-text-secondary"
            }`}
          >
            <LayoutGrid className="size-3.5" />
            Cards
          </button>
          <button
            type="button"
            onClick={() => setView("table")}
            aria-pressed={view === "table"}
            className={`flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium ${
              view === "table" ? "bg-dt-surface-warm text-dt-burnt-orange" : "text-dt-text-secondary"
            }`}
          >
            <TableIcon className="size-3.5" />
            Table
          </button>
        </div>
      </div>

      <div className="mb-4 flex flex-col gap-3 md:flex-row md:items-center">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-dt-text-secondary" aria-hidden />
          <Input
            aria-label="Search clients"
            placeholder="Search clients"
            value={q}
            onChange={(e) => {
              setQ(e.target.value);
              setPage(1);
            }}
            className="pl-9"
          />
        </div>
        <Select
          aria-label="Filter by status"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
          className="md:w-44"
        >
          <option value="">All statuses</option>
          {statuses.map((s) => (
            <option key={s} value={s}>
              {s.charAt(0) + s.slice(1).toLowerCase()}
            </option>
          ))}
        </Select>
        <Select
          aria-label="Sort clients"
          value={sort}
          onChange={(e) => {
            setSort(e.target.value as SortKey);
            setPage(1);
          }}
          className="md:w-56"
        >
          {SORTS.map((s) => (
            <option key={s.key} value={s.key}>
              {s.label}
            </option>
          ))}
        </Select>
        {filtering && (
          <Button
            size="sm"
            variant="ghost"
            onClick={() => {
              setQ("");
              setStatus("");
              setPage(1);
            }}
          >
            <X className="mr-1 size-3.5" aria-hidden />
            Clear filters
          </Button>
        )}
      </div>

      {isLoading && <LoadingState label="Loading clients…" />}
      {isError && <ErrorState onRetry={() => refetch()} />}
      {data && data.length === 0 && <EmptyState icon={Building2} title="No clients yet" />}
      {data && data.length > 0 && filtered.length === 0 && (
        <EmptyState icon={Building2} title="No clients match" description="Try a different search or clear the filters." />
      )}

      {rows.length > 0 && view === "cards" && (
        <div className="grid auto-rows-fr gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {rows.map((c) => (
            <ClientCard key={c.id} c={c} />
          ))}
        </div>
      )}

      {rows.length > 0 && view === "table" && (
        <Card className="overflow-hidden p-0">
          <div className="overflow-x-auto">
            <Table>
              <Thead>
                <tr>
                  <Th>Client</Th>
                  <Th>Total Requests</Th>
                  <Th>Active Requests</Th>
                  <Th>Shared with Client</Th>
                  <Th>Latest Request</Th>
                  <Th>Status</Th>
                  <Th>
                    <span className="sr-only">Actions</span>
                  </Th>
                </tr>
              </Thead>
              <tbody>
                {rows.map((c) => (
                  <Tr key={c.id}>
                    <Td className="font-medium">
                      <Link href={`/clients/${c.id}`} className="hover:text-dt-burnt-orange">
                        {c.name}
                      </Link>
                    </Td>
                    <Td>
                      <Link href={`/requests?client_id=${c.id}`} className="hover:text-dt-burnt-orange">
                        {c.total_requests}
                      </Link>
                    </Td>
                    <Td>
                      <Link
                        href={`/requests?client_id=${c.id}&status=active`}
                        className="hover:text-dt-burnt-orange"
                      >
                        {c.active_requests}
                      </Link>
                    </Td>
                    <Td>{c.client_visible_count}</Td>
                    <Td>{c.latest_request_at ? formatDate(c.latest_request_at) : "—"}</Td>
                    <Td>
                      <StatusBadge status={c.status} />
                    </Td>
                    <Td>
                      <ViewAsClientLink kind="client" previewRef={c.id} from="/clients" clientName={c.name} compact />
                    </Td>
                  </Tr>
                ))}
              </tbody>
            </Table>
          </div>
        </Card>
      )}

      {filtered.length > 0 && (
        <div className="mt-4">
          <TalentPagination
            page={current}
            pageSize={pageSize}
            pageSizes={view === "cards" ? CARD_SIZES : TABLE_SIZES}
            total={filtered.length}
            totalPages={totalPages}
            onPageChange={setPage}
            onPageSizeChange={(size) => {
              setPageSize(size);
              setPage(1);
            }}
            noun={["client", "clients"]}
          />
        </div>
      )}
    </div>
  );
}
