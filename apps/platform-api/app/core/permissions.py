"""Canonical DijiOne authorization catalog (Phase 2 CR §19-20, §29).

Single source of truth for every ``Role`` / ``Permission`` / ``RolePermission``
row Platform Core ships with. Both the Alembic migration (one-time backfill)
and ``scripts/seed.py`` (repeatable local reseed) import this module so the
two never drift.

Role/permission *keys* here are plain strings, including the DijiTalentFlow
role keys ("TALENT_CLIENT", "TA_MEMBER", …) — Platform Core owns the Role/
Permission catalog tables (every module's roles are registered into it), but
must not import talent-api's ``TalentFlowRole`` enum across the service
boundary (CR §11), so those role keys are inlined as literals here. talent-api
keeps its own copy of the same literal set in
``apps/talent-api/app/core/constants.py`` for type-safe internal use; the
seed values must be kept in sync by convention (documented in
``docs/platform/service-contracts.md``), the same "hand-kept-in-sync" pattern
already used for the frontend/backend enum mirrors.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.core.constants import MODULE_ATWORK, MODULE_BIRTHDAY, MODULE_ONSITE, MODULE_TALENT_FLOW, PlatformRole


@dataclass(frozen=True)
class PermissionDef:
    key: str
    name: str
    description: str
    module_key: str | None
    category: str


@dataclass(frozen=True)
class RoleDef:
    key: str
    name: str
    description: str
    module_key: str | None
    permissions: tuple[str, ...]


# --- Platform permissions (module_key=None) --------------------------------

PLATFORM_PERMISSIONS: list[PermissionDef] = [
    PermissionDef(
        "platform.admin.access", "Access Admin Center",
        "View the DijiOne Admin Center navigation and dashboard.", None, "Administration",
    ),
    PermissionDef(
        "platform.admin.manage_users", "Manage Users",
        "Activate/deactivate users, assign platform role (PLATFORM_USER/PLATFORM_ADMIN), "
        "manage module assignments and client scope.", None, "Administration",
    ),
    PermissionDef(
        "platform.admin.manage_admins", "Manage Administrators",
        "Grant or revoke SUPER_ADMIN / PLATFORM_ADMIN platform roles.", None, "Administration",
    ),
    PermissionDef(
        "platform.admin.manage_modules", "Manage Modules",
        "View and edit the DijiOne module registry.", None, "Administration",
    ),
    PermissionDef(
        "platform.admin.manage_roles", "Manage Roles & Permissions",
        "View role/permission catalog and edit non-system roles.", None, "Administration",
    ),
    PermissionDef(
        "platform.admin.manage_client_scopes", "Manage Client Access",
        "Assign client/portfolio scope to module assignments.", None, "Administration",
    ),
    PermissionDef(
        "platform.admin.view_audit", "View Audit Log",
        "Inspect platform administrative audit history.", None, "Administration",
    ),
    PermissionDef(
        "platform.admin.view_notifications", "View Notifications",
        "View platform email notification history, delivery status and settings (shows recipient "
        "addresses).", None, "Administration",
    ),
    PermissionDef(
        "platform.admin.manage_notifications", "Manage Notifications",
        "Retry failed notifications, process the queue, switch notification events on or off and "
        "manage the DEV/UAT test-recipient list.", None, "Administration",
    ),
    PermissionDef(
        "platform.admin.view_as", "View As User",
        "Open a read-only session that shows an internal employee's applications exactly as that "
        "employee sees them. Also requires the SUPER_ADMIN role; every session is audited.", None,
        "Administration",
    ),
]

PLATFORM_ROLES: list[RoleDef] = [
    RoleDef(
        PlatformRole.SUPER_ADMIN.value, "Super Admin",
        "Full platform administration, including managing other administrators.", None,
        tuple(p.key for p in PLATFORM_PERMISSIONS),
    ),
    RoleDef(
        PlatformRole.PLATFORM_ADMIN.value, "Platform Admin",
        "Manages ordinary users, module access, roles and client scope. "
        "Cannot manage other administrators.", None,
        (
            "platform.admin.access",
            "platform.admin.manage_users",
            "platform.admin.manage_modules",
            "platform.admin.manage_client_scopes",
            "platform.admin.view_audit",
            "platform.admin.view_notifications",
            "platform.admin.manage_notifications",
        ),
    ),
    RoleDef(
        PlatformRole.PLATFORM_USER.value, "Platform User",
        "Standard authenticated DijiOne user with only assigned module access.", None, (),
    ),
]


# --- DijiTalentFlow permissions (module_key="talent-flow") -----------------
# Platform Core stores these rows so it can resolve talent-flow permissions
# into signed JWT claims at login (Phase 2.5) — it does not implement or
# depend on any talent-flow business logic (CR §6.2).

TALENT_PERMISSIONS: list[PermissionDef] = [
    PermissionDef(
        "talent.workspace.staff", "Staff Workspace Access",
        "Internal marker granting cross-client Talent Acquisition Workspace visibility "
        "(vs. the single-tenant Client Workspace).", MODULE_TALENT_FLOW, "Administration",
    ),
    PermissionDef(
        "talent.dashboard.read_own", "View Own Dashboard", "View the client dashboard for one's own organization.",
        MODULE_TALENT_FLOW, "Requests",
    ),
    PermissionDef(
        "talent.dashboard.read", "View Operations Dashboard", "View the cross-client TA operations dashboard.",
        MODULE_TALENT_FLOW, "Requests",
    ),
    PermissionDef(
        "talent.clients.read", "View Client Portfolios", "View the cross-client portfolio list.",
        MODULE_TALENT_FLOW, "Requests",
    ),
    PermissionDef(
        "talent.clients.preview", "View as Client (read-only)",
        "Preview the external client workspace for a client in one's portfolio, read-only, "
        "without the client's link or verification code. Every preview is audited.",
        MODULE_TALENT_FLOW, "Requests",
    ),
    PermissionDef(
        "talent.requests.read_own", "View Own Requests", "View talent requests for one's own organization.",
        MODULE_TALENT_FLOW, "Requests",
    ),
    PermissionDef(
        "talent.requests.read", "View All Requests", "View talent requests across authorized clients.",
        MODULE_TALENT_FLOW, "Requests",
    ),
    PermissionDef(
        "talent.requests.create", "Create Talent Request (retired)",
        "Not granted to any role — DijiTalentFlow is not a client intake portal "
        "(DijiTalentFlow real-data local validation, 2026-09-01). Kept in the "
        "catalog rather than deleted so historical RolePermission/audit rows "
        "referencing it remain valid; TalentRequest creation is not currently "
        "reachable through any role.",
        MODULE_TALENT_FLOW, "Requests",
    ),
    PermissionDef(
        "talent.requests.update", "Update Request Stage/Status", "Update recruitment stage and TA status.",
        MODULE_TALENT_FLOW, "Requests",
    ),
    PermissionDef(
        "talent.requests.review", "Review Requests (Customer Success)",
        "Approve, reject or request clarification on a pending talent request.",
        MODULE_TALENT_FLOW, "Customer Success",
    ),
    PermissionDef(
        "talent.candidates.read_client_safe", "View Client-Safe Candidates",
        "View candidates approved for client visibility on one's own requests.",
        MODULE_TALENT_FLOW, "Candidates",
    ),
    PermissionDef(
        "talent.candidates.read", "View Candidate Pool", "View the full master candidate pool.",
        MODULE_TALENT_FLOW, "Candidates",
    ),
    PermissionDef(
        "talent.candidates.manage", "Manage Candidates (retired)",
        "Not granted to any role — the Candidate master now originates from the "
        "Recruitment Source (Lever), not manual entry (DijiTalentFlow real-data "
        "completion, 2026-09-02). Kept in the catalog rather than deleted so "
        "historical RolePermission/audit rows referencing it remain valid.",
        MODULE_TALENT_FLOW, "Candidates",
    ),
    PermissionDef(
        "talent.applications.read", "View Applications", "View candidate-to-request applications.",
        MODULE_TALENT_FLOW, "Applications",
    ),
    PermissionDef(
        "talent.applications.create", "Create Application", "Link a candidate to a talent request.",
        MODULE_TALENT_FLOW, "Applications",
    ),
    PermissionDef(
        "talent.applications.update", "Update Application", "Update application stage, status, score, visibility.",
        MODULE_TALENT_FLOW, "Applications",
    ),
    PermissionDef(
        "talent.interviews.read_own", "View Own Interviews", "View interviews for one's own organization.",
        MODULE_TALENT_FLOW, "Interviews",
    ),
    PermissionDef(
        "talent.interviews.read", "View Interviews", "View the cross-client interview manager.",
        MODULE_TALENT_FLOW, "Interviews",
    ),
    PermissionDef(
        "talent.interviews.manage", "Manage Interviews", "Schedule and update interview status.",
        MODULE_TALENT_FLOW, "Interviews",
    ),
    PermissionDef(
        "talent.messages.read_own", "View Own Messages", "View messages on one's own requests.",
        MODULE_TALENT_FLOW, "Messages",
    ),
    PermissionDef(
        "talent.messages.read", "View Messages", "View messages across authorized requests.",
        MODULE_TALENT_FLOW, "Messages",
    ),
    PermissionDef(
        "talent.messages.create", "Send Message", "Send a message on a talent request.",
        MODULE_TALENT_FLOW, "Messages",
    ),
    PermissionDef(
        "talent.documents.read_own", "View Own Documents", "View documents on one's own requests.",
        MODULE_TALENT_FLOW, "Documents",
    ),
    PermissionDef(
        "talent.documents.read", "View Documents", "View documents across authorized requests.",
        MODULE_TALENT_FLOW, "Documents",
    ),
    PermissionDef(
        "talent.documents.create", "Upload Document", "Upload a document to a talent request.",
        MODULE_TALENT_FLOW, "Documents",
    ),
]

_TA_MEMBER_PERMISSIONS = (
    "talent.workspace.staff",
    "talent.dashboard.read",
    "talent.clients.read",
    "talent.requests.read",
    "talent.requests.update",
    "talent.candidates.read",
    "talent.applications.read",
    "talent.applications.create",
    "talent.applications.update",
    "talent.interviews.read",
    "talent.interviews.manage",
    "talent.messages.read",
    "talent.messages.create",
    "talent.documents.read",
    "talent.documents.create",
)

TALENT_ROLES: list[RoleDef] = [
    RoleDef(
        "TALENT_CLIENT", "Talent Client",
        "External client user scoped to their own organization's requests.", MODULE_TALENT_FLOW,
        (
            "talent.dashboard.read_own",
            "talent.requests.read_own",
            "talent.candidates.read_client_safe",
            "talent.interviews.read_own",
            "talent.messages.read_own",
            "talent.messages.create",
            "talent.documents.read_own",
            "talent.documents.create",
        ),
    ),
    RoleDef(
        "TA_MEMBER", "Talent Acquisition Member",
        "Talent Acquisition staff with cross-client operational access.", MODULE_TALENT_FLOW,
        _TA_MEMBER_PERMISSIONS,
    ),
    RoleDef(
        "CUSTOMER_SUCCESS", "Customer Success",
        "Reviews and approves incoming talent requests in addition to standard staff access.",
        MODULE_TALENT_FLOW,
        _TA_MEMBER_PERMISSIONS + ("talent.requests.review", "talent.clients.preview"),
    ),
    RoleDef(
        "TA_MANAGER", "TA Manager",
        "TA Member permissions plus Customer Success review rights and cross-client oversight.",
        MODULE_TALENT_FLOW,
        _TA_MEMBER_PERMISSIONS + ("talent.requests.review", "talent.clients.preview"),
    ),
]


# --- DijiBirthday permissions (module_key="birthday") ----------------------
# Platform Core stores these rows so it can resolve birthday permissions
# into signed JWT claims at login — it does not implement or depend on any
# birthday-api business logic.

BIRTHDAY_PERMISSIONS: list[PermissionDef] = [
    PermissionDef(
        "birthday.dashboard.read", "View Dashboard", "View the DijiBirthday dashboard.",
        MODULE_BIRTHDAY, "Dashboard",
    ),
    PermissionDef(
        "birthday.orders.read", "View Cake Orders", "View the cake orders register and order detail.",
        MODULE_BIRTHDAY, "Orders",
    ),
    PermissionDef(
        "birthday.orders.create", "Create Manual Order", "Manually create a birthday cake order.",
        MODULE_BIRTHDAY, "Orders",
    ),
    PermissionDef(
        "birthday.orders.update", "Edit Order", "Edit an existing birthday cake order.",
        MODULE_BIRTHDAY, "Orders",
    ),
    PermissionDef(
        "birthday.orders.hold_release", "Hold/Release Orders", "Place an order on hold or release it.",
        MODULE_BIRTHDAY, "Orders",
    ),
    PermissionDef(
        "birthday.orders.cancel", "Cancel Order", "Cancel a birthday cake order.",
        MODULE_BIRTHDAY, "Orders",
    ),
    PermissionDef(
        "birthday.orders.send_supplier", "Send Order to Supplier", "Send/resend an order to its supplier.",
        MODULE_BIRTHDAY, "Orders",
    ),
    PermissionDef(
        "birthday.orders.verify", "Verify Delivery Address",
        "Mark a delivery address VERIFIED — the one routine checkpoint that "
        "auto-releases a standard order to its supplier.",
        MODULE_BIRTHDAY, "Orders",
    ),
    PermissionDef(
        "birthday.orders.review", "Confirm & Release Flagged Orders",
        "One-click release for an order flagged into REQUIRES_REVIEW.",
        MODULE_BIRTHDAY, "Orders",
    ),
    PermissionDef(
        "birthday.orders.delete", "Delete Draft Orders", "Hard-delete a never-actioned DRAFT order.",
        MODULE_BIRTHDAY, "Orders",
    ),
    PermissionDef(
        "birthday.orders.reopen", "Reopen Cancelled Order",
        "Reopen a CANCELLED order through the guarded reopen workflow (Phase 1.6).",
        MODULE_BIRTHDAY, "Orders",
    ),
    PermissionDef(
        "birthday.suppliers.read", "View Suppliers", "View the supplier directory.",
        MODULE_BIRTHDAY, "Suppliers",
    ),
    PermissionDef(
        "birthday.suppliers.manage", "Manage Suppliers", "Create/update suppliers, locations and catalogue.",
        MODULE_BIRTHDAY, "Suppliers",
    ),
    PermissionDef(
        "birthday.config.manage", "Manage Detection Configuration", "Edit birthday detection thresholds/window.",
        MODULE_BIRTHDAY, "Administration",
    ),
    PermissionDef(
        "birthday.portal.access", "Supplier Portal Access", "Access the supplier portal.",
        MODULE_BIRTHDAY, "Supplier Portal",
    ),
    PermissionDef(
        "birthday.portal.respond", "Respond to Orders (Supplier)", "Confirm/request change/reject an order.",
        MODULE_BIRTHDAY, "Supplier Portal",
    ),
]

BIRTHDAY_ROLES: list[RoleDef] = [
    RoleDef(
        "BIRTHDAY_USER", "HR/Birthday User", "View dashboard, upcoming birthdays, and orders.", MODULE_BIRTHDAY,
        ("birthday.dashboard.read", "birthday.orders.read", "birthday.suppliers.read"),
    ),
    RoleDef(
        "BIRTHDAY_ADMIN", "HR/Birthday Admin", "Full order/supplier/config management.", MODULE_BIRTHDAY,
        tuple(
            p.key for p in BIRTHDAY_PERMISSIONS
            if p.key not in ("birthday.portal.access", "birthday.portal.respond")
        ),
    ),
    RoleDef(
        "BIRTHDAY_SUPPLIER", "Birthday Supplier", "Isolated supplier-portal-only role.", MODULE_BIRTHDAY,
        ("birthday.portal.access", "birthday.portal.respond"),
    ),
]


# --- Diji On-site permissions (module_key="onsite") ------------------------
# Registration data only: Platform Core resolves these into signed JWT
# claims at login. It does not implement or call any onsite-api logic (see
# docs/onsite/architecture.md).

ONSITE_PERMISSIONS: list[PermissionDef] = [
    PermissionDef(
        "onsite.dashboard.read", "View Dashboard", "View the Diji On-site dashboard.",
        MODULE_ONSITE, "Dashboard",
    ),
    PermissionDef(
        "onsite.attendance.read", "View Attendance", "View employee-level attendance activity and history.",
        MODULE_ONSITE, "Attendance",
    ),
    PermissionDef(
        "onsite.exceptions.read", "View Items Needing Review", "View attendance items flagged for review.",
        MODULE_ONSITE, "Attendance",
    ),
    PermissionDef(
        "onsite.exceptions.manage", "Review Attendance Exceptions",
        "Open, justify, resolve and reopen attendance review cases (administrative records only; fingerprint "
        "records and identity mappings are never changed).",
        MODULE_ONSITE, "Attendance",
    ),
    PermissionDef(
        "onsite.health.read", "View Site Health", "View site feed health, sync runs and technical details.",
        MODULE_ONSITE, "Administration",
    ),
    PermissionDef(
        "onsite.identity.read", "View Identity Match Report",
        "View the attendance EmpCode to Employee Number identity match report.",
        MODULE_ONSITE, "Administration",
    ),
    PermissionDef(
        "onsite.identity.manage", "Manage Identity Mappings",
        "Create, close, correct, reassign and reject verified ZKBioTime ID to BambooHR employee mappings.",
        MODULE_ONSITE, "Administration",
    ),
    PermissionDef(
        "onsite.sync.request", "Request Sync", "Request an on-demand attendance sync.",
        MODULE_ONSITE, "Administration",
    ),
    PermissionDef(
        "onsite.sites.manage", "Manage Sites", "Enable or disable sites and edit site settings.",
        MODULE_ONSITE, "Administration",
    ),
]

_ONSITE_VIEWER_PERMISSIONS = ("onsite.dashboard.read", "onsite.attendance.read", "onsite.exceptions.read")
ONSITE_USER_NAME = "On-site User"
ONSITE_USER_DESCRIPTION = "View the dashboard, recorded fingerprint activity, reports and attendance review cases."
ONSITE_ADMIN_DESCRIPTION = (
    "On-site User permissions plus attendance review decisions, site health, identity mappings, sync requests, "
    "site management and granting On-site User access."
)

ONSITE_ROLES: list[RoleDef] = [
    # v0.9 two-role model: key ONSITE_VIEWER is unchanged, displayed as "On-site User".
    RoleDef(
        "ONSITE_VIEWER", ONSITE_USER_NAME, ONSITE_USER_DESCRIPTION, MODULE_ONSITE, _ONSITE_VIEWER_PERMISSIONS,
    ),
    RoleDef(
        "ONSITE_ADMIN", "On-site Admin", ONSITE_ADMIN_DESCRIPTION,
        MODULE_ONSITE,
        _ONSITE_VIEWER_PERMISSIONS
        + ("onsite.exceptions.manage", "onsite.health.read", "onsite.identity.read", "onsite.identity.manage",
           "onsite.sync.request", "onsite.sites.manage"),
    ),
]

# DijiAtWork catalog; enforcement lives in atwork-api.
ATWORK_PERMISSIONS: list[PermissionDef] = [
    PermissionDef("atwork.access", "Access DijiAtWork", "Open the DijiAtWork application.", MODULE_ATWORK, "Access"),
    PermissionDef(
        "atwork.management.access", "Access Management", "Open the DijiAtWork Management area.",
        MODULE_ATWORK, "Management",
    ),
    PermissionDef(
        "atwork.attendance.read_own", "View Own Attendance", "View your own attendance status and history.",
        MODULE_ATWORK, "Attendance",
    ),
    PermissionDef(
        "atwork.attendance.record_own", "Record Own Attendance", "Check in, check out and record your own breaks.",
        MODULE_ATWORK, "Attendance",
    ),
    PermissionDef(
        "atwork.corrections.request_own", "Request Own Corrections", "Request corrections to your own attendance.",
        MODULE_ATWORK, "Corrections",
    ),
    PermissionDef(
        "atwork.attendance.read", "View All Attendance", "View attendance for all employees.",
        MODULE_ATWORK, "Management",
    ),
    PermissionDef(
        "atwork.corrections.review", "Review Corrections", "View correction requests and their proposed values.",
        MODULE_ATWORK, "Corrections",
    ),
    PermissionDef(
        "atwork.corrections.approve", "Decide Corrections", "Approve or reject correction requests from other employees.",
        MODULE_ATWORK, "Corrections",
    ),
    PermissionDef("atwork.reports.read", "View Reports", "View attendance reports.", MODULE_ATWORK, "Reports"),
    PermissionDef("atwork.reports.export", "Export Reports", "Export attendance reports.", MODULE_ATWORK, "Reports"),
    PermissionDef(
        "atwork.settings.manage", "Manage Settings", "Change DijiAtWork operational settings.", MODULE_ATWORK, "Management",
    ),
    PermissionDef("atwork.audit.read", "View Audit History", "View the attendance audit history.", MODULE_ATWORK, "Management"),
    PermissionDef(
        "atwork.bp.access", "Business Partner Access",
        "Use Management features for the employees assigned to you as a Business Partner.",
        MODULE_ATWORK, "Management",
    ),
]

_ATWORK_EMPLOYEE_PERMISSIONS = (
    "atwork.access", "atwork.attendance.read_own", "atwork.attendance.record_own", "atwork.corrections.request_own",
)
_ATWORK_MANAGEMENT_PERMISSIONS = (
    "atwork.management.access", "atwork.attendance.read", "atwork.corrections.review", "atwork.corrections.approve",
    "atwork.reports.read", "atwork.reports.export", "atwork.settings.manage", "atwork.audit.read",
)

# A Business Partner gets the operational Management features (attendance, correction review and
# decisions, reports and exports) for assigned employees only. DijiAtWork limits every one of these
# to the BP's active assignments; it never grants Management access, settings, audit or role admin.
_ATWORK_BP_PERMISSIONS = (
    "atwork.bp.access", "atwork.attendance.read", "atwork.corrections.review", "atwork.corrections.approve",
    "atwork.reports.read", "atwork.reports.export",
)

ATWORK_ROLES: list[RoleDef] = [
    RoleDef("ATWORK_USER", "DijiAtWork User", "Access DijiAtWork.", MODULE_ATWORK, _ATWORK_EMPLOYEE_PERMISSIONS),
    RoleDef(
        "ATWORK_MANAGER", "DijiAtWork Manager", "User access plus the DijiAtWork Management area.",
        MODULE_ATWORK, _ATWORK_EMPLOYEE_PERMISSIONS + _ATWORK_MANAGEMENT_PERMISSIONS,
    ),
    RoleDef(
        "ATWORK_BP", "DijiAtWork Business Partner",
        "User access plus Management features for assigned employees only.",
        MODULE_ATWORK, _ATWORK_EMPLOYEE_PERMISSIONS + _ATWORK_BP_PERMISSIONS,
    ),
]

# Default access (module_baseline_roles) applies to every active DijiOne user. For someone who
# is not an eligible employee (verified internal identity + employee record, see
# AuthorizationService.is_eligible_employee) the default grant carries only these permissions:
# they can open the application, but actions that need an attendance identity stay closed.
# Explicit assignments (direct, group) are never limited by this.
BASELINE_UNVERIFIED_PERMISSIONS: dict[str, frozenset[str]] = {
    MODULE_ATWORK: frozenset({"atwork.access"}),
}

# --- Delegated application access administration -----------------------------
# An Application Administrator is appointed per application (table
# ``application_administrators``). The appointment, not an assignment, grants one of
# the two administrator-only roles below. They carry no business permission, and
# no assignment or group grant may use them (``APPOINTMENT_ONLY_ROLES``).


@dataclass(frozen=True)
class DelegationDef:
    module_key: str
    prefix: str
    display_name: str
    admin_role: str
    owner_role: str
    # Employee roles an appointment may authorise its holder to grant. External-user roles
    # (TALENT_CLIENT, BIRTHDAY_SUPPLIER) and the administrator-only roles are never delegable.
    delegable_roles: tuple[str, ...]
    # Implied (unsaved) appointments: holding ``role`` through an ordinary DIRECT or GROUP grant
    # (never a baseline) makes an eligible employee an access administrator of this application
    # who may grant only ``grantable`` (always a subset of ``delegable_roles``; never appoints
    # administrators). An explicit appointment row always takes precedence. Owner decision
    # 2026-11-19: every On-site Admin may grant, change and revoke On-site User access.
    implied_by: tuple[tuple[str, tuple[str, ...]], ...] = ()

    @property
    def manage_permission(self) -> str:
        return f"{self.prefix}.access.manage"

    @property
    def manage_admins_permission(self) -> str:
        return f"{self.prefix}.access.manage_admins"


DELEGATION: dict[str, DelegationDef] = {
    d.module_key: d
    for d in (
        DelegationDef(MODULE_TALENT_FLOW, "talent", "DijiTalentFlow", "TALENT_ACCESS_ADMIN", "TALENT_ACCESS_OWNER",
                      ("TA_MEMBER", "CUSTOMER_SUCCESS", "TA_MANAGER")),
        DelegationDef(MODULE_BIRTHDAY, "birthday", "DIJI Birthday", "BIRTHDAY_ACCESS_ADMIN", "BIRTHDAY_ACCESS_OWNER",
                      ("BIRTHDAY_USER", "BIRTHDAY_ADMIN")),
        DelegationDef(MODULE_ONSITE, "onsite", "Diji On-site", "ONSITE_ACCESS_ADMIN", "ONSITE_ACCESS_OWNER",
                      ("ONSITE_VIEWER", "ONSITE_ADMIN"), implied_by=(("ONSITE_ADMIN", ("ONSITE_VIEWER",)),)),
        DelegationDef(MODULE_ATWORK, "atwork", "DijiAtWork", "ATWORK_ACCESS_ADMIN", "ATWORK_ACCESS_OWNER",
                      ("ATWORK_MANAGER",)),
    )
}

ACCESS_PERMISSIONS: list[PermissionDef] = [
    p
    for d in DELEGATION.values()
    for p in (
        PermissionDef(
            d.manage_permission, "Manage Application Access",
            f"Grant, change and remove employees' access to {d.display_name} within the delegated authority.",
            d.module_key, "Access Management",
        ),
        PermissionDef(
            d.manage_admins_permission, "Appoint Application Administrators",
            f"Appoint and remove other {d.display_name} access administrators within the holder's own authority.",
            d.module_key, "Access Management",
        ),
    )
]

ACCESS_ROLES: list[RoleDef] = [
    r
    for d in DELEGATION.values()
    for r in (
        RoleDef(
            d.admin_role, "Access Administrator",
            f"Appointed by a Super Admin to manage employee access to {d.display_name}. No business permissions.",
            d.module_key, (d.manage_permission,),
        ),
        RoleDef(
            d.owner_role, "Access Administrator (can appoint)",
            f"Access Administrator for {d.display_name} who may also appoint other administrators.",
            d.module_key, (d.manage_permission, d.manage_admins_permission),
        ),
    )
]

# (module_key, role) pairs granted only through an appointment.
APPOINTMENT_ONLY_ROLES: frozenset[tuple[str, str]] = frozenset(
    (d.module_key, role) for d in DELEGATION.values() for role in (d.admin_role, d.owner_role)
)

ALL_PERMISSIONS: list[PermissionDef] = (
    PLATFORM_PERMISSIONS + TALENT_PERMISSIONS + BIRTHDAY_PERMISSIONS + ONSITE_PERMISSIONS + ATWORK_PERMISSIONS
    + ACCESS_PERMISSIONS
)
ALL_ROLES: list[RoleDef] = PLATFORM_ROLES + TALENT_ROLES + BIRTHDAY_ROLES + ONSITE_ROLES + ATWORK_ROLES + ACCESS_ROLES
