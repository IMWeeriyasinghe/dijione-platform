MODULE_ATWORK = "atwork"
SERVICE_NAME = "atwork-api"
PERM_ACCESS = "atwork.access"
PERM_MANAGEMENT_ACCESS = "atwork.management.access"
PERM_BP_ACCESS = "atwork.bp.access"           # employee holds BP role
PERM_ACCESS_MANAGE = "atwork.access.manage"   # can grant/revoke BP role
PERM_ATTENDANCE_READ_OWN = "atwork.attendance.read_own"
PERM_ATTENDANCE_RECORD_OWN = "atwork.attendance.record_own"
PERM_CORRECTIONS_REQUEST_OWN = "atwork.corrections.request_own"
PERM_ATTENDANCE_READ = "atwork.attendance.read"
PERM_CORRECTIONS_REVIEW = "atwork.corrections.review"
PERM_CORRECTIONS_APPROVE = "atwork.corrections.approve"
PERM_REPORTS_READ = "atwork.reports.read"
PERM_REPORTS_EXPORT = "atwork.reports.export"
PERM_SETTINGS_MANAGE = "atwork.settings.manage"
PERM_AUDIT_READ = "atwork.audit.read"

WORK_MODES = ("OFFICE", "REMOTE", "CLIENT_SITE")
STATUS_OPEN = "OPEN"
STATUS_COMPLETED = "COMPLETED"
# A previous workday's session whose check-out awaits an approved correction.
STATUS_PENDING_CORRECTION = "PENDING_CORRECTION"

CORRECTION_PENDING = "PENDING"
CORRECTION_APPROVED = "APPROVED"
CORRECTION_REJECTED = "REJECTED"
CORRECTION_WITHDRAWN = "WITHDRAWN"
CORRECTION_AMEND = "AMEND"
CORRECTION_CREATE_MISSING = "CREATE_MISSING"
