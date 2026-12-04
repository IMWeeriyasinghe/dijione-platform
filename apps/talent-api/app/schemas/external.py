from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class RedeemRequest(BaseModel):
    # The raw magic-link token, read by the SPA from the URL fragment and
    # POSTed here. Never appears in a query string, a path, or a log.
    token: str = Field(min_length=1, max_length=512)


class RedeemResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds until the session JWT expires


class OtpRequiredResponse(BaseModel):
    """Returned by /redeem when the grant has a contact_email — signals the
    portal to present the OTP verification step before issuing a session.

    ``challenge_token`` is a UUID string (not the integer DB pk) — it is
    unpredictable and not guessable via enumeration (C.6).
    ``email_sent`` is True only when the mail transport accepted the message
    (SUBMITTED); False means a null transport simulated it (local/CI only).
    """

    status: str = "otp_required"
    challenge_token: str
    masked_email: str
    email_sent: bool
    expires_in: int  # seconds the code stays valid
    resend_after: int  # seconds before another code may be requested


class VerifyOtpRequest(BaseModel):
    # The link token that started this flow — binds the challenge to the
    # grant the caller actually holds, not just to a challenge identifier.
    token: str = Field(min_length=1, max_length=512)
    challenge_token: str = Field(min_length=36, max_length=36)
    otp_code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")


class VerifyOtpResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


# --- TA grant management (staff-authenticated) --------------------------


class GrantCreateRequest(BaseModel):
    client_id: int
    contact_name: str = Field(default="", max_length=255)
    # Mandatory as of Enhancement 1 — OTP is sent exclusively to this address.
    contact_email: EmailStr = Field(max_length=255)
    # None → the configured default (14 days). Bounded so a TA cannot mint
    # an effectively-indefinite link (plan B.5: "No indefinite grants").
    expires_in_days: int | None = Field(default=None, ge=1, le=90)
    # An explicit expiry date picker (plan §H2) sends this instead of a day
    # count — a TA thinks in "expires on <date>", not "in N days". When
    # both are given, expires_at wins. Bounds (now+[1,90]d) are enforced in
    # MagicLinkService.create_grant, where "now" is meaningful — a Field
    # constraint here can't see the current time.
    expires_at: datetime | None = None


class GrantExtendRequest(BaseModel):
    """Extend-only: moves expires_at forward, never back — shortening is
    what Revoke is for. Same now+[1,90]d bound as create; also validated
    against the grant's *current* expires_at in the service."""

    expires_at: datetime | None = None
    expires_in_days: int | None = Field(default=None, ge=1, le=90)


class GrantRegenerateRequest(BaseModel):
    """Optional body for regenerate. Honoured only when the existing link
    has no registered recipient (administrative remediation); a link that
    already has a recipient keeps it — the recipient is never changed by
    regeneration."""

    contact_email: EmailStr | None = Field(default=None, max_length=255)
    contact_name: str | None = Field(default=None, max_length=255)


class GrantOut(BaseModel):
    """Admin view of a grant — never the raw token, only its non-secret
    prefix. ``status`` is derived (ACTIVE / EXPIRED / REVOKED)."""

    public_id: str
    client_id: int
    client_name: str
    scope_type: str
    contact_name: str
    contact_email: str
    token_prefix: str
    status: str
    issued_by_user_id: int
    issued_at: datetime
    expires_at: datetime
    redeemed_at: datetime | None
    last_used_at: datetime | None
    use_count: int
    revoked_at: datetime | None
    revoked_by_user_id: int | None
    # True when the encrypted_token column is populated and Copy Link is usable.
    has_recoverable_token: bool = False
    # C.13: True when the grant has no contact_email and cannot pass OTP
    # verification without administrative remediation (regenerate the link).
    needs_remediation: bool = False


class GrantCreatedOut(GrantOut):
    """Returned once, from create/regenerate only — carries the raw token
    and the one-time access URL. Never persisted, never returned again."""

    raw_token: str
    access_url: str


class CopyLinkResponse(BaseModel):
    """Returned by the copy-link admin endpoint. The raw token is decrypted
    server-side and returned once to the authenticated staff caller — it is
    never logged or included in any audit payload body."""

    public_id: str
    raw_token: str
    access_url: str


class GrantPageOut(BaseModel):
    """One server-side page of the caller's authorised grants."""

    items: list[GrantOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class ClientPreviewContextOut(BaseModel):
    """Who is being previewed. ``grant_*`` is set only for an access-link
    preview; a client-portfolio preview never implies an active link."""

    kind: str
    client_id: int
    client_name: str
    grant_public_id: str | None = None
    grant_status: str | None = None
