from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# Year-independent sanity window for the operational start date: within a
# year either side of today (works in any year without code changes).
OPERATIONAL_START_WINDOW_DAYS = 365
MAX_SUPPLIER_LEAD_TIME_DAYS = 60
MAX_ALERT_RECIPIENTS = 20
MIN_ORDER_CREATION_WINDOW_DAYS = 1
MAX_ORDER_CREATION_WINDOW_DAYS = 90
MIN_SUPPLIER_RELEASE_WINDOW_DAYS = 1
MAX_SUPPLIER_RELEASE_WINDOW_DAYS = 60


class DetectionConfigRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    normal_threshold_days: int
    short_notice_threshold_days: int
    urgent_threshold_days: int
    window_lookback_days: int
    window_lookahead_days: int
    default_quantity: int
    verify_buffer_days: int
    acknowledgement_sla_hours: int
    auto_release_enabled: bool
    operational_start_date: date | None = None
    supplier_lead_time_days: int = 7
    first_eligible_birthday: date | None = None
    clean_start_applied_at: datetime | None = None
    clean_start_applied_by: int | None = None
    clean_start_excluded_count: int | None = None
    clean_start_first_eligible: date | None = None
    supplier_release_window_days: int = 14
    ops_alert_recipients: str | None = None
    updated_by: int | None


class DetectionConfigUpdate(BaseModel):
    normal_threshold_days: int | None = None
    short_notice_threshold_days: int | None = None
    urgent_threshold_days: int | None = None
    window_lookback_days: int | None = None
    window_lookahead_days: int | None = Field(
        default=None, ge=MIN_ORDER_CREATION_WINDOW_DAYS, le=MAX_ORDER_CREATION_WINDOW_DAYS
    )
    default_quantity: int | None = None
    verify_buffer_days: int | None = None
    acknowledgement_sla_hours: int | None = None
    auto_release_enabled: bool | None = None
    operational_start_date: date | None = None
    supplier_lead_time_days: int | None = Field(default=None, ge=0, le=MAX_SUPPLIER_LEAD_TIME_DAYS)
    supplier_release_window_days: int | None = Field(
        default=None, ge=MIN_SUPPLIER_RELEASE_WINDOW_DAYS, le=MAX_SUPPLIER_RELEASE_WINDOW_DAYS
    )
    # P&C operational alert recipients (comma/semicolon/newline separated).
    ops_alert_recipients: str | None = Field(default=None, max_length=4000)

    @field_validator("ops_alert_recipients")
    @classmethod
    def _valid_recipients(cls, value: str | None) -> str | None:
        if value is None:
            return None
        from app.services.internal_alert_service import invalid_recipients, parse_recipients

        bad = invalid_recipients(value)
        if bad:
            raise ValueError(f"Not a valid email address: {', '.join(bad[:3])}")
        emails = parse_recipients(value)
        if len(emails) > MAX_ALERT_RECIPIENTS:
            raise ValueError(f"At most {MAX_ALERT_RECIPIENTS} alert recipients")
        return "\n".join(emails) or None

    @field_validator("operational_start_date")
    @classmethod
    def _start_date_in_window(cls, value: date | None) -> date | None:
        if value is None:
            return value
        today = datetime.now(UTC).date()
        window = timedelta(days=OPERATIONAL_START_WINDOW_DAYS)
        if not (today - window <= value <= today + window):
            raise ValueError(
                f"Operational start date must be within {OPERATIONAL_START_WINDOW_DAYS} days of today"
            )
        return value

    @model_validator(mode="after")
    def _preparation_at_least_release(self) -> DetectionConfigUpdate:
        prep = self.window_lookahead_days
        release = self.supplier_release_window_days
        if prep is not None and release is not None and prep < release:
            raise ValueError(
                f"Order Preparation Window ({prep} days) must be greater than or equal to "
                f"the Supplier Release Window ({release} days) so that orders exist before "
                "the release window opens."
            )
        return self


class CleanStartPreview(BaseModel):
    operational_start_date: date | None
    supplier_lead_time_days: int
    first_eligible_birthday: date | None
    total: int
    by_status: dict[str, int]
    released_to_supplier: int
    already_applied: bool
    clean_start_applied_at: datetime | None = None
    clean_start_excluded_count: int | None = None


class CleanStartApply(BaseModel):
    """The admin must echo the boundary they previewed, so a settings
    change between preview and confirm cannot apply a different cut-off."""

    confirm: bool
    first_eligible_birthday: date
