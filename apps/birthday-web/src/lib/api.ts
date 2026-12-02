import type {
  AddressVerificationUpdateInput,
  BirthdayDashboardSummary,
  BirthdayOrderCreateInput,
  BirthdayOrderListResponse,
  BirthdayOrderOut,
  BirthdayOrderUpdateInput,
  BirthdaySummaryOut,
  BirthdayUpcomingResponse,
  ConfirmReleaseInput,
  DeliveryAddressUpdateInput,
  OrderIssueCreateInput,
  OrderIssueOut,
  ReadinessCheckResponse,
  SpecialRequirementCreateInput,
  SpecialRequirementOut,
  SupplierCatalogueItemCreateInput,
  SupplierCatalogueItemOut,
  SupplierCatalogueItemUpdateInput,
  SupplierCreateInput,
  SupplierListResponse,
  SupplierLocationCreateInput,
  SupplierLocationOut,
  SupplierOut,
  SupplierUpdateInput,
  SupplierUserCreateInput,
  SupplierUserOut,
  SupplierUserUpdateInput,
  TestEmailRecipientCreateInput,
  TestEmailRecipientListResponse,
  TestEmailRecipientOut,
  TestEmailRecipientUpdateInput,
  UpcomingBirthdaysResponse,
  VerifyAddressInput,
  VerifyAddressResponse,
} from "@dijione/contracts";
import { qs, request } from "@dijione/auth-client";

export { ApiError } from "@dijione/auth-client";

// --- Release metadata --------------------------------------------
// Deliberately NOT "/api/birthday/..." (that prefix has its own basePath:
// false rewrite in next.config.ts proxying to birthday-api) — /api/meta is
// a route INSIDE this app itself, so it lives at this app's own basePath
// ("/birthday", see next.config.ts) and must be fetched at that exact
// path. A bare fetch("/api/meta") would resolve to this origin's root and
// 404 once reached through the DijiOne shell (docs/platform/versioning.md
// has the full explanation) — confirmed correct both standalone and
// through the shell's /birthday/:path* wildcard proxy.
export const getReleaseMetadata = () =>
  request<{ release_date: string | null; is_production: boolean }>("/birthday/api/meta");

// --- Dashboard -------------------------------------------------
export const getDashboardSummary = () => request<BirthdayDashboardSummary>("/api/birthday/dashboard");
export const getSummary = () => request<BirthdaySummaryOut>("/api/birthday/summary");
export const getUpcoming = (daysAhead?: number) =>
  request<BirthdayUpcomingResponse>(`/api/birthday/upcoming${qs({ days_ahead: daysAhead })}`);

// Live-BambooHR-driven employee-birthday directory (distinct from
// getUpcoming above, which only lists already-detected/ordered
// BirthdayOrder rows). Powers the Upcoming Birthdays page.
export const getUpcomingBirthdays = (params: {
  days?: number;
  search?: string;
  filter?: string;
  cake_status_filter?: string;
  province?: string;
  sort_by?: string;
  sort_direction?: string;
  page?: number;
  page_size?: number;
} = {}) => request<UpcomingBirthdaysResponse>(`/api/birthday/employees/upcoming-birthdays${qs(params)}`);

// --- Team-member data freshness / manual refresh (Phase 1.5 §B) --------
export type PeopleFreshness = {
  available: boolean;
  auto_refresh: string;
  last_successful_sync_at?: string | null;
  source?: string;
  reason?: string;
};
export const getPeopleFreshness = () => request<PeopleFreshness>("/api/birthday/people/freshness");
export const refreshPeople = () =>
  request<{ run_id: string; status: string }>("/api/birthday/people/refresh", { method: "POST" });

// --- Orders -------------------------------------------------
export const listOrders = (params: {
  search?: string;
  status_filter?: string;
  lead_time_class?: string;
  office_location?: string;
  supplier_id?: number;
  address_verification_status?: string;
  due?: "today" | "tomorrow" | "overdue";
  has_open_issue?: boolean;
  verify?: "overdue";
  acceptance?: "awaiting" | "overdue";
  sort_by?: string;
  sort_direction?: string;
  page?: number;
  page_size?: number;
} = {}) => request<BirthdayOrderListResponse>(`/api/birthday/orders${qs(params)}`);

export const getOrder = (id: number) => request<BirthdayOrderOut>(`/api/birthday/orders/${id}`);

export const createOrder = (payload: BirthdayOrderCreateInput) =>
  request<BirthdayOrderOut>("/api/birthday/orders", { method: "POST", body: JSON.stringify(payload) });

export const updateOrder = (id: number, payload: BirthdayOrderUpdateInput) =>
  request<BirthdayOrderOut>(`/api/birthday/orders/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });

export const holdOrder = (id: number, hold_reason: string) =>
  request<BirthdayOrderOut>(`/api/birthday/orders/${id}/hold`, {
    method: "POST",
    body: JSON.stringify({ hold_reason }),
  });

export const releaseOrder = (id: number, note?: string) =>
  request<BirthdayOrderOut>(`/api/birthday/orders/${id}/release`, {
    method: "POST",
    body: JSON.stringify({ note }),
  });

export const cancelOrder = (id: number, reason?: string) =>
  request<BirthdayOrderOut>(`/api/birthday/orders/${id}/cancel`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });

// Phase 1.6 §14 — the dedicated, non-bypassable Reopen command.
export const reopenOrder = (id: number, reason: string) =>
  request<BirthdayOrderOut>(`/api/birthday/orders/${id}/reopen`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });

export const addSpecialRequirement = (id: number, payload: SpecialRequirementCreateInput) =>
  request<SpecialRequirementOut>(`/api/birthday/orders/${id}/special-requirements`, {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const updateAddressVerification = (id: number, payload: AddressVerificationUpdateInput) =>
  request<BirthdayOrderOut>(`/api/birthday/orders/${id}/address-verification`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });

export const updateDeliveryAddress = (id: number, payload: DeliveryAddressUpdateInput) =>
  request<BirthdayOrderOut>(`/api/birthday/orders/${id}/delivery-address`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });

export const refreshOrderContact = (id: number) =>
  request<BirthdayOrderOut>(`/api/birthday/orders/${id}/refresh-contact`, { method: "POST" });

export const sendOrderToSupplier =(id: number) =>
  request<BirthdayOrderOut>(`/api/birthday/orders/${id}/send-to-supplier`, { method: "POST" });

export const resendOrderToSupplier = (id: number) =>
  request<BirthdayOrderOut>(`/api/birthday/orders/${id}/resend`, { method: "POST" });

export const deleteOrder = (id: number) =>
  request<void>(`/api/birthday/orders/${id}`, { method: "DELETE" });

export const getOrderReadiness = (id: number) =>
  request<ReadinessCheckResponse>(`/api/birthday/orders/${id}/readiness`);

// "Verification is the approval" (plan §K) — the one routine human
// checkpoint. Auto-releases a standard order; flags a non-standard one
// into REQUIRES_REVIEW for confirmRelease below.
export const verifyAddress = (id: number, payload: VerifyAddressInput = {}) =>
  request<VerifyAddressResponse>(`/api/birthday/orders/${id}/verify`, {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const confirmRelease = (id: number, payload: ConfirmReleaseInput = {}) =>
  request<BirthdayOrderOut>(`/api/birthday/orders/${id}/confirm-release`, {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const listOrderIssues = (id: number) =>
  request<OrderIssueOut[]>(`/api/birthday/orders/${id}/issues`);

export const raiseOrderIssue = (id: number, payload: OrderIssueCreateInput) =>
  request<OrderIssueOut>(`/api/birthday/orders/${id}/issues`, {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const resolveOrderIssue = (id: number, issueId: number, resolution_detail: string) =>
  request<OrderIssueOut>(`/api/birthday/orders/${id}/issues/${issueId}/resolve`, {
    method: "PATCH",
    body: JSON.stringify({ resolution_detail }),
  });

// --- Suppliers -------------------------------------------------
export const listSuppliers = (params: {
  search?: string;
  status_filter?: string;
  sort_by?: string;
  sort_direction?: string;
  page?: number;
  page_size?: number;
} = {}) => request<SupplierListResponse>(`/api/birthday/suppliers${qs(params)}`);

export const getSupplier = (id: number) => request<SupplierOut>(`/api/birthday/suppliers/${id}`);

export const createSupplier = (payload: SupplierCreateInput) =>
  request<SupplierOut>("/api/birthday/suppliers", { method: "POST", body: JSON.stringify(payload) });

export const updateSupplier = (id: number, payload: SupplierUpdateInput) =>
  request<SupplierOut>(`/api/birthday/suppliers/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });

export const listSupplierLocations = (supplierId: number) =>
  request<SupplierLocationOut[]>(`/api/birthday/suppliers/${supplierId}/locations`);

export const addSupplierLocation = (supplierId: number, payload: SupplierLocationCreateInput) =>
  request<SupplierLocationOut>(`/api/birthday/suppliers/${supplierId}/locations`, {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const listSupplierCatalogue = (supplierId: number) =>
  request<SupplierCatalogueItemOut[]>(`/api/birthday/suppliers/${supplierId}/catalogue`);

export const addSupplierCatalogueItem = (supplierId: number, payload: SupplierCatalogueItemCreateInput) =>
  request<SupplierCatalogueItemOut>(`/api/birthday/suppliers/${supplierId}/catalogue`, {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const updateSupplierCatalogueItem = (
  supplierId: number,
  itemId: number,
  payload: SupplierCatalogueItemUpdateInput
) =>
  request<SupplierCatalogueItemOut>(`/api/birthday/suppliers/${supplierId}/catalogue/${itemId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });

// --- Supplier Users -------------------------------------------------
export const listSupplierUsers = (supplierId: number) =>
  request<SupplierUserOut[]>(`/api/birthday/suppliers/${supplierId}/users`);

export const createSupplierUser = (supplierId: number, payload: SupplierUserCreateInput) =>
  request<SupplierUserOut>(`/api/birthday/suppliers/${supplierId}/users`, {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const updateSupplierUser = (supplierId: number, userId: number, payload: SupplierUserUpdateInput) =>
  request<SupplierUserOut>(`/api/birthday/suppliers/${supplierId}/users/${userId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });

export const inviteSupplierUser = (supplierId: number, userId: number) =>
  request<import("@dijione/contracts").SupplierUserInviteOut>(
    `/api/birthday/suppliers/${supplierId}/users/${userId}/invite`,
    { method: "POST" },
  );

// --- Admin -------------------------------------------------
// Calls the same detection service the production external scheduler
// triggers — for UAT/ops use, never a separate/duplicated detection path.
export type RunDetectionResult = {
  run_id: string;
  employees_scanned: number;
  orders_created: number;
  orders_existing: number;
  exceptions: number;
  ineligible_skipped: number;
  errors: Array<{ employee_id: string | null; error: string }>;
};

export const runBirthdayDetection = () =>
  request<RunDetectionResult>("/api/birthday/admin/run-detection", { method: "POST" });

export type ScanRunOut = {
  run_id: string;
  trigger: string;
  started_at: string | null;
  finished_at: string | null;
  employees_scanned: number;
  orders_created: number;
  orders_existing: number;
  exceptions: number;
  ineligible_skipped: number;
  errors: Array<{ employee_id: string | null; error: string }>;
};

export const listScanRuns = (limit?: number) =>
  request<ScanRunOut[]>(`/api/birthday/admin/scan-runs${qs({ limit })}`);

// --- Config -------------------------------------------------
export type DetectionConfig = {
  id: number;
  normal_threshold_days: number;
  short_notice_threshold_days: number;
  urgent_threshold_days: number;
  window_lookback_days: number;
  window_lookahead_days: number;
  supplier_release_window_days: number;
  default_quantity: number;
  verify_buffer_days: number;
  acknowledgement_sla_hours: number;
  auto_release_enabled: boolean;
  operational_start_date: string | null;
  supplier_lead_time_days: number;
  first_eligible_birthday: string | null;
  clean_start_applied_at: string | null;
  clean_start_applied_by: number | null;
  clean_start_excluded_count: number | null;
  clean_start_first_eligible: string | null;
  ops_alert_recipients?: string | null;
  updated_by: number | null;
};

export type CleanStartPreview = {
  operational_start_date: string | null;
  supplier_lead_time_days: number;
  first_eligible_birthday: string | null;
  total: number;
  by_status: Record<string, number>;
  released_to_supplier: number;
  already_applied: boolean;
  clean_start_applied_at: string | null;
  clean_start_excluded_count: number | null;
};

export const getCleanStartPreview = () =>
  request<CleanStartPreview>("/api/birthday/config/clean-start/preview");

export const applyCleanStart = (firstEligibleBirthday: string) =>
  request<CleanStartPreview>("/api/birthday/config/clean-start", {
    method: "POST",
    body: JSON.stringify({ confirm: true, first_eligible_birthday: firstEligibleBirthday }),
  });

export const getConfig = () => request<DetectionConfig>("/api/birthday/config");

export const updateConfig = (payload: Partial<DetectionConfig>) =>
  request<DetectionConfig>("/api/birthday/config", { method: "PATCH", body: JSON.stringify(payload) });

// --- Unified Timeline + messaging (Phase 1 §G) ----------------------
export const getOrderTimeline = (id: number) =>
  request<import("@dijione/contracts").OrderTimelineResponse>(`/api/birthday/orders/${id}/timeline`);

export const postOrderMessage = (
  id: number,
  body: string,
  opts: { issue_id?: number | null; also_email?: boolean } = {},
) =>
  request<import("@dijione/contracts").OrderTimelineResponse>(`/api/birthday/orders/${id}/messages`, {
    method: "POST",
    body: JSON.stringify({ body, issue_id: opts.issue_id ?? null, also_email: opts.also_email ?? false }),
  });

// --- Unmatched supplier email queue (Phase 1 §1.5) -----------------
export const listUnmatchedEmails = (include_resolved = false) =>
  request<import("@dijione/contracts").InboundEmailOut[]>(
    `/api/birthday/inbound-emails${qs({ include_resolved: include_resolved || undefined })}`,
  );

export const linkUnmatchedEmail = (
  id: number,
  payload: import("@dijione/contracts").InboundEmailLinkInput,
) =>
  request<import("@dijione/contracts").InboundEmailOut>(`/api/birthday/inbound-emails/${id}/link`, {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const dismissUnmatchedEmail = (id: number) =>
  request<import("@dijione/contracts").InboundEmailOut>(`/api/birthday/inbound-emails/${id}/dismiss`, {
    method: "POST",
  });

// --- Supplier setup readiness (Phase 1 §1.6) ----------------------
export const getSupplierReadiness = (supplierId: number) =>
  request<import("@dijione/contracts").SupplierSetupReadiness>(
    `/api/birthday/suppliers/${supplierId}/readiness`,
  );

export const markSupplierUserInvited = (supplierId: number, userId: number) =>
  request<import("@dijione/contracts").SupplierUserOut>(
    `/api/birthday/suppliers/${supplierId}/users/${userId}`,
    { method: "PATCH", body: JSON.stringify({ mark_invited: true }) },
  );

// Read-only supplier-portal impersonation (Phase 1.5 §C).
export const impersonateSupplierUser = (supplierId: number, userId: number) =>
  request<{ access_token: string; portal_url: string; expires_in: number }>(
    `/api/birthday/suppliers/${supplierId}/users/${userId}/impersonate`,
    { method: "POST" },
  );

// --- Email Safety (non-production outbound-recipient allowlist) ----
// Backend enforces require_non_production() independently of anything
// here — this client simply calls the route; in PROD the route itself
// 404s (docs/platform/email-architecture.md), so no separate frontend
// guard is needed against these calls themselves.
export const listTestEmailRecipients = () =>
  request<TestEmailRecipientListResponse>("/api/birthday/admin/test-email-recipients");

export type RecipientEmployee = {
  full_name: string;
  email_address: string;
  department: string | null;
  already_recipient: boolean;
};

/** Active employees (People domain / BambooHR) to fill in a recipient. Grants nothing. */
export const searchRecipientEmployees = (q: string, signal?: AbortSignal) =>
  request<{ items: RecipientEmployee[] }>(
    `/api/birthday/admin/test-email-recipients/employee-search?q=${encodeURIComponent(q)}`,
    { signal },
  );

/** Whether each allowlisted address still belongs to an active employee (informational). */
export const getRecipientEmployeeMatches = () =>
  request<{ available: boolean; matches: Record<string, "ACTIVE_EMPLOYEE" | "NOT_AN_ACTIVE_EMPLOYEE"> }>(
    "/api/birthday/admin/test-email-recipients/employee-matches",
  );

export const createTestEmailRecipient = (payload: TestEmailRecipientCreateInput) =>
  request<TestEmailRecipientOut>("/api/birthday/admin/test-email-recipients", {
    method: "POST",
    body: JSON.stringify(payload),
  });

export const updateTestEmailRecipient = (id: number, payload: TestEmailRecipientUpdateInput) =>
  request<TestEmailRecipientOut>(`/api/birthday/admin/test-email-recipients/${id}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });

export const deleteTestEmailRecipient = (id: number) =>
  request<void>(`/api/birthday/admin/test-email-recipients/${id}`, { method: "DELETE" });
