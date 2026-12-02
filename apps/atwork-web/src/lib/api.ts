"use client";

import { ApiError, authorizedFetch, qs } from "@dijione/auth-client";

// Same token and relative-path conventions as the shared request helper, which
// does not expose the backend's machine-readable error code.
export class AtworkError extends ApiError {
  code: string | null;
  constructor(status: number, message: string, code: string | null) {
    super(status, message);
    this.code = code;
  }
}

async function send(path: string, init: RequestInit = {}): Promise<Response> {
  const res = await authorizedFetch(path, { ...init, headers: { "Content-Type": "application/json" } });
  if (res.ok) return res;
  let detail = res.statusText;
  let code: string | null = null;
  try {
    const body = await res.json();
    code = typeof body.code === "string" ? body.code : null;
    if (typeof body.detail === "string") detail = body.detail;
    else if (Array.isArray(body.detail)) detail = "Please check the values you entered.";
  } catch {
    // no JSON body
  }
  throw new AtworkError(res.status, detail, code);
}

async function json<T>(path: string, init?: RequestInit): Promise<T> {
  return (await send(path, init)).json() as Promise<T>;
}

const post = <T>(path: string, body: unknown) => json<T>(path, { method: "POST", body: JSON.stringify(body) });

export type WorkMode = "OFFICE" | "REMOTE" | "CLIENT_SITE";
export type AttendanceState = "NOT_CHECKED_IN" | "WORKING" | "ON_BREAK";
/** Confirmed time; provisional_seconds is unverified time kept out of it. */
export type Totals = { gross_seconds: number; break_seconds: number; net_seconds: number; provisional_seconds?: number };
export type DayTotals = Totals & { date: string };
export type Break = { id: string; started_at: string; ended_at: string | null };
export type Session = {
  id: string; work_mode: WorkMode; status: "OPEN" | "PENDING_CORRECTION" | "COMPLETED"; check_in_at: string; check_out_at: string | null;
  time_zone: string; origin: string; correction_count: number; breaks: Break[]; totals: Totals;
  /** Longer than the missed check-out threshold and not yet confirmed by Management.
   * Its totals then count nothing; the raw duration is elapsed_seconds. */
  unverified?: boolean;
  elapsed_seconds?: number;
};
export type PendingSession = {
  session_id: string; work_mode: WorkMode; check_in_at: string; pending_since: string;
  correction_state: "PENDING" | "NEEDS_RESUBMIT"; correction_id: string | null;
};
export type Status = {
  state: AttendanceState; server_time: string; time_zone: string; session: Session | null;
  pending_sessions?: PendingSession[]; previous_session_check_out_available?: boolean;
};
export type ActionResult = { replayed: boolean; state: AttendanceState; server_time: string; session: Session };
export type Today = { date: string; time_zone: string; server_time: string; session_count: number; totals: Totals; sessions: Session[] };
export type History = {
  date_from: string; date_to: string; time_zone: string; total: number; limit: number; offset: number;
  daily_totals: DayTotals[]; sessions: Session[];
};
export type Policy = {
  enabled_work_modes: WorkMode[]; business_time_zone: string; missed_checkout_hours: number;
  time_format: "24h" | "12h"; default_history_days: number; server_time: string;
};
export type ProposedBreak = { started_at: string; ended_at: string };
export type CorrectionValues = {
  status?: string; work_mode: WorkMode; check_in_at: string; check_out_at: string | null;
  breaks: { started_at: string; ended_at: string | null }[];
};
export type CorrectionStatus = "PENDING" | "APPROVED" | "REJECTED" | "WITHDRAWN";
export type Correction = {
  id: string; platform_user_id: number; employee_name: string; kind: "AMEND" | "CREATE_MISSING"; status: CorrectionStatus;
  session_id: string | null; reason: string; original: CorrectionValues | null; proposed: CorrectionValues;
  reviewer_name: string | null; reviewed_at: string | null; decision_note: string | null;
  created_at: string; updated_at: string; can_decide: boolean;
};
export type Page<T> = { total: number; limit: number; offset: number; items: T[] };
export type CorrectionInput = {
  client_request_id: string; session_id?: string; reason: string; work_mode?: WorkMode;
  check_in_at?: string; check_out_at?: string; breaks?: ProposedBreak[];
};
export type LiveEmployee = { platform_user_id: number; employee_name: string; state: "WORKING" | "ON_BREAK"; session: Session; overdue: boolean };
export type MissedCheckout = {
  session_id: string; platform_user_id: number; employee_name: string; work_mode: WorkMode;
  check_in_at: string; open_seconds: number; break_open: boolean; status?: "OPEN" | "PENDING_CORRECTION";
};
export type Overview = {
  date: string; time_zone: string; server_time: string; working_count: number; on_break_count: number;
  completed_today: number; exception_count: number; pending_corrections: number | null; totals: Totals;
  schedule_counts?: Record<string, number>; open_past_shift_end?: number;
  required_minutes?: number | null; worked_minutes?: number; pending_leave_count?: number;
  working: LiveEmployee[]; on_break: LiveEmployee[];
  completed: { platform_user_id: number; employee_name: string; session: Session }[];
  exceptions: MissedCheckout[];
};
export type Employee = { platform_user_id: number; employee_name: string; email: string | null; client?: string; state: AttendanceState };
export type EmployeeHistory = Omit<History, never> & { employee: Employee };
export type AuditEvent = {
  id: string; action: string; entity_type: string; entity_id: string; session_id: string | null;
  actor_user_id: number; actor_name: string; subject_user_id: number; subject_name: string;
  occurred_at: string; before_state: Record<string, unknown> | null; after_state: Record<string, unknown> | null;
};
export type EmployeeSummaryItem = { platform_user_id: number; employee_name: string; client?: string; session_count: number; totals: Totals };
export type ClientAdoption = { client: string; eligible_employees: number | null; adopted_employees: number; adoption_pct: number | null; office_sessions: number; remote_sessions: number; net_hours: number; unverified_hours: number };
export type Analytics = { date_from: string; date_to: string; time_zone: string; directory_available: boolean; by_client: ClientAdoption[] };
export type BPGrant = { platform_user_id: number; full_name: string; work_email: string | null; employee_count: number; granted_at: string; granted_by: number };
export type BPScopeEmployee = { platform_user_id: number; employee_name: string; work_email: string | null; client: string };
export type WorkforceSearchResult = { platform_user_id: number | null; display_name: string; work_email: string; department: string };
export type ReportSummary = {
  date_from: string; date_to: string; time_zone: string; session_count: number; totals: Totals;
  by_work_mode: (Totals & { work_mode: WorkMode })[]; by_day: DayTotals[];
  employee_total: number; limit: number; offset: number;
  by_employee: EmployeeSummaryItem[];
  chart_employees: EmployeeSummaryItem[];
};
export type Settings = {
  enabled_work_modes: WorkMode[]; business_time_zone: string; missed_checkout_hours: number;
  time_format: "24h" | "12h"; default_history_days: number; grace_minutes?: number; version: number;
};
export type LateMissingItem = {
  platform_user_id: number; employee_name: string; work_date: string; status: string; reason: string | null;
  shift: string | null; time_zone: string | null; expected_start: string | null; expected_end: string | null;
  check_in_at: string | null; late_minutes: number | null; grace_minutes: number; holiday_calendar: string | null;
  session_id: string | null; pending_leave?: boolean;
} & Partial<WorkdayHours>;
export type LateMissingReport = {
  date_from: string; date_to: string; total: number; limit: number; offset: number;
  by_status: Record<string, number>; items: LateMissingItem[];
};
export type MySchedule = {
  available: boolean; status: string; reason: string | null; work_date: string | null; kind: string | null;
  shift: string | null; time_zone: string | null; holiday_calendar: string | null; expected_start: string | null;
  expected_end: string | null; ends_next_day: boolean; grace_minutes: number | null; check_in_at: string | null;
  late_minutes: number | null; pending_leave?: boolean; server_time: string;
  next_work_date?: string | null; next_expected_start?: string | null; next_expected_end?: string | null; next_time_zone?: string | null;
} & Partial<WorkdayHours>;
export type WorkdayHours = {
  leave_timing: string | null; scheduled_minutes: number | null; approved_leave_minutes: number;
  required_minutes: number | null; worked_minutes: number; break_minutes: number; remaining_minutes: number | null;
};
export type Workday = WorkdayHours & {
  work_date: string; kind: string; status: string; reason: string | null; shift: string | null; time_zone: string | null;
  expected_start: string | null; expected_end: string | null; check_in_at: string | null; late_minutes: number | null;
  pending_leave: boolean;
};
export type LeaveCategory = {
  id: string; name: string; units: "hours" | "days" | string; balance: number; policy_type: string; balance_controlled: boolean;
};
export type LeaveDay = { date: string; default_hours: number; working: boolean; note: string | null };
export type LeaveOptions = {
  writes_enabled: boolean; as_of: string; categories: LeaveCategory[]; days: LeaveDay[];
  work_pattern: string | null; holiday_calendar: string | null;
  conflicts?: LeaveConflict[]; conflict_check?: "OK" | "UNAVAILABLE";
};
export type LeaveConflict = { source: "BAMBOOHR" | "SUBMISSION"; request_id: string | null; status: string; start_date: string; end_date: string };
export type LeaveSubmission = {
  id: number; state: string; failure: string | null; bamboohr_request_id: string | null; bamboohr_status: string | null;
  category_id: string; start_date: string; end_date: string; daily: [string, number][]; submitted_at: string;
};
export type LeaveRequestItem = {
  request_id: string; category_id: string; category_name: string | null; start_date: string; end_date: string;
  status: string; amount: number; unit: string; origin: "DIJIATWORK" | "BAMBOOHR"; requested_at?: string | null;
};
export type MyLeave = { requests: LeaveRequestItem[]; submissions: LeaveSubmission[]; live?: boolean };
export type ReportFilters = { date_from?: string; date_to?: string; user_id?: string; work_mode?: string; client?: string; q?: string };
export type ReportSortParams = { sort_by?: string; sort_dir?: "asc" | "desc" };
export type SessionReportItem = { platform_user_id: number; employee_name: string; session: Session; period_totals: Totals };
export type SessionsReport = { date_from: string; date_to: string; time_zone: string; total: number; limit: number; offset: number; by_status: Record<string, number>; by_mode: Record<string, number>; items: SessionReportItem[] };
export type RangeParams = { date_from?: string; date_to?: string; limit?: number; offset?: number };

const A = "/api/atwork/attendance";
const C = "/api/atwork/corrections";
const M = "/api/atwork/management";

export const attendance = {
  policy: () => json<Policy>(`${A}/policy`),
  schedule: () => json<MySchedule>(`${A}/schedule`),
  workdays: (date_from: string, date_to: string) => json<Workday[]>(`${A}/workdays${qs({ date_from, date_to })}`),
  leaveOptions: (date_from: string, date_to: string) => json<LeaveOptions>(`${A}/leave/options${qs({ date_from, date_to })}`),
  requestLeave: (body: {
    client_request_id: string; category_id: string; date_from: string; date_to: string;
    daily: { date: string; amount: number }[]; note?: string;
  }) => post<LeaveSubmission>(`${A}/leave-requests`, body),
  reconcileLeave: (id: number) => post<LeaveSubmission>(`${A}/leave-requests/${id}/reconcile`, {}),
  myLeave: () => json<MyLeave>(`${A}/leave/requests`),
  status: () => json<Status>(`${A}/status`),
  today: () => json<Today>(`${A}/today`),
  history: (p: RangeParams) => json<History>(`${A}/history${qs(p)}`),
  session: (id: string) => json<Session>(`${A}/sessions/${encodeURIComponent(id)}`),
  checkIn: (work_mode: WorkMode, client_request_id: string) => post<ActionResult>(`${A}/check-in`, { work_mode, client_request_id }),
  startBreak: (client_request_id: string) => post<ActionResult>(`${A}/breaks/start`, { client_request_id }),
  endBreak: (client_request_id: string) => post<ActionResult>(`${A}/breaks/end`, { client_request_id }),
  checkOut: (client_request_id: string) => post<ActionResult>(`${A}/check-out`, { client_request_id }),
};

export const corrections = {
  list: (p: { status?: string; limit?: number; offset?: number }) => json<Page<Correction>>(`${C}${qs(p)}`),
  get: (id: string) => json<Correction>(`${C}/${encodeURIComponent(id)}`),
  submit: (body: CorrectionInput) => post<Correction>(C, body),
  withdraw: (id: string) => post<Correction>(`${C}/${encodeURIComponent(id)}/withdraw`, {}),
};

export const management = {
  overview: () => json<Overview>(`${M}/overview`),
  employees: (p: { q?: string; client?: string; limit?: number; offset?: number }) => json<Page<Employee>>(`${M}/employees${qs(p)}`),
  employeeHistory: (id: string, p: RangeParams) => json<EmployeeHistory>(`${M}/employees/${encodeURIComponent(id)}/attendance${qs(p)}`),
  session: (id: string) => json<{ employee: Employee; session: Session }>(`${M}/sessions/${encodeURIComponent(id)}`),
  corrections: (p: { status?: string; date_from?: string; date_to?: string; q?: string; limit?: number; offset?: number }) => json<Page<Correction>>(`${M}/corrections${qs(p)}`),
  correction: (id: string) => json<Correction>(`${M}/corrections/${encodeURIComponent(id)}`),
  approve: (id: string, note?: string) => post<Correction>(`${M}/corrections/${encodeURIComponent(id)}/approve`, { note: note || null }),
  reject: (id: string, reason: string) => post<Correction>(`${M}/corrections/${encodeURIComponent(id)}/reject`, { reason }),
  audit: (p: { action?: string; user_id?: string; session_id?: string; date_from?: string; date_to?: string; limit?: number; offset?: number }) =>
    json<Page<AuditEvent>>(`${M}/audit${qs(p)}`),
  report: (p: ReportFilters & ReportSortParams & { limit?: number; offset?: number }) => json<ReportSummary>(`${M}/reports/summary${qs(p)}`),
  reportSessions: (p: ReportFilters & ReportSortParams & { limit?: number; offset?: number }) => json<SessionsReport>(`${M}/reports/sessions${qs(p)}`),
  missed: (p: ReportFilters) => json<{ threshold_hours: number; total: number; items: MissedCheckout[] }>(`${M}/reports/missed-checkouts${qs(p)}`),
  lateMissing: (p: ReportFilters & { status?: string; limit?: number; offset?: number }) =>
    json<LateMissingReport>(`${M}/reports/late-missing${qs(p)}`),
  correctionReport: (p: ReportFilters) => json<{ total: number; by_status: Record<string, number> }>(`${M}/reports/corrections${qs(p)}`),
  analytics: (p: { date_from?: string; date_to?: string }) => json<Analytics>(`${M}/analytics${qs(p)}`),
  bps: () => json<{ items: BPGrant[] }>(`${M}/bp`),
  bpEmployeeSearch: (q: string) => json<WorkforceSearchResult[]>(`${M}/bp/employee-search?q=${encodeURIComponent(q)}`),
  grantBP: (target_user_id: number) => json<BPGrant>(`${M}/bp`, { method: "POST", body: JSON.stringify({ target_user_id }) }),
  revokeBP: (bp_user_id: number) => send(`${M}/bp/${bp_user_id}/revoke`, { method: "POST" }),
  bpScope: (bp_user_id: number) => json<BPScopeEmployee[]>(`${M}/bp/${bp_user_id}/scope`),
  addBPScope: (bp_user_id: number, employee_user_id: number) =>
    json<unknown>(`${M}/bp/${bp_user_id}/scope`, { method: "POST", body: JSON.stringify({ employee_user_id }) }),
  removeBPScope: (bp_user_id: number, employee_user_id: number) =>
    send(`${M}/bp/${bp_user_id}/scope/${employee_user_id}`, { method: "DELETE" }),
  settings: () => json<Settings>(`${M}/settings`),
  saveSettings: (body: Settings) => json<Settings>(`${M}/settings`, { method: "PUT", body: JSON.stringify(body) }),
  async download(report: string, format: "csv" | "xlsx", filters: ReportFilters & { q?: string; status?: string }) {
    const res = await send(`${M}/reports/export${qs({ report, format, ...filters })}`);
    const name = /filename="([^"]+)"/.exec(res.headers.get("content-disposition") ?? "")?.[1] ?? `dijiatwork-${report}.${format}`;
    const url = URL.createObjectURL(await res.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    link.click();
    URL.revokeObjectURL(url);
  },
};

const MESSAGES: Record<string, string> = {
  ALREADY_CHECKED_IN: "You are already checked in. Your status has been refreshed.",
  NOT_CHECKED_IN: "You are not checked in. Your status has been refreshed.",
  BREAK_ALREADY_ACTIVE: "You are already on a break.",
  NO_ACTIVE_BREAK: "You are not on a break.",
  BREAK_STILL_OPEN: "End your break before checking out.",
  IDEMPOTENCY_CONFLICT: "That action conflicted with an earlier attempt. Please try again.",
  TIMELINE_CONFLICT: "The server clock is behind your latest record. Please try again shortly.",
  CONCURRENT_UPDATE: "Another change was in progress. Please try again.",
  WORK_MODE_DISABLED: "That work mode is not currently available.",
  SESSION_NOT_FOUND: "That attendance session could not be found.",
  CORRECTION_ALREADY_PENDING: "A pending request already covers this session or these times.",
  CORRECTION_NO_CHANGES: "Your proposed values match the current record.",
  SESSION_OVERLAP: "These times overlap another attendance session.",
  CORRECTION_STALE: "The session changed after this request was made. Reject it and ask the employee for a new one.",
  CORRECTION_NOT_PENDING: "This request has already been decided or withdrawn.",
  LEAVE_WRITES_DISABLED: "Sending leave requests to BambooHR is turned off. Request leave in BambooHR as usual.",
  LEAVE_IDENTITY_UNAVAILABLE: "Your account isn't linked to a BambooHR record yet.",
  LEAVE_OUTCOME_UNKNOWN: "We're still confirming your previous request with BambooHR. Check My Leave first.",
  INSUFFICIENT_BALANCE: "You don't have enough balance for this request.",
  CATEGORY_NOT_AVAILABLE: "This leave category isn't available to you in BambooHR.",
  OVERLAPPING_REQUEST: "You already have leave requested or approved on these dates.",
  PREVIOUS_SESSION_UNRESOLVED: "Finish your previous workday first: send a new check-out request for it.",
  SELF_DECISION_FORBIDDEN: "You cannot decide a correction to your own attendance.",
  SETTINGS_CONFLICT: "Someone else changed the settings. Reload them and try again.",
};

/** A network failure or 5xx: the server may or may not have applied the action. */
export function isUncertain(error: unknown): boolean {
  return !(error instanceof ApiError) || error.status >= 500;
}

export function errorMessage(error: unknown): string {
  if (error instanceof AtworkError && error.code && MESSAGES[error.code]) return MESSAGES[error.code];
  if (error instanceof ApiError) {
    if (error.status === 401) return "Your session has expired. Please sign in again.";
    if (error.status === 403) return error.message.startsWith("Missing") ? "You do not have permission to do this." : error.message;
    if (error.status >= 500) return "DijiAtWork could not complete this. Please try again.";
    return error.message;
  }
  return "We could not reach DijiAtWork. Check your connection and try again.";
}

export function newRequestId(): string {
  return crypto.randomUUID();
}
