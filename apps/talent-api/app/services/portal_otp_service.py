"""Portal OTP service — issue and verify email OTP challenges.

Security model (C.1–C.13):
- OTP codes generated with ``secrets`` module (CSPRNG).
- Codes stored as HMAC-SHA256 keyed by ``portal_otp_hmac_secret``; plaintext
  never reaches the database.
- Challenge identifiers exposed to clients are UUID strings (``challenge_token``),
  not sequential integer PKs.
- 60-second resend cooldown enforced at the DB level (``last_sent_at``).
- Previous challenges for the same grant are invalidated (marked used) before
  a new one is created.
- Verification uses ``hmac.compare_digest`` (constant-time comparison).
- OTP email is not sent unless the mail transport confirms delivery
  (``result.sent == True`` or outcome is ``SIMULATED``/``SUBMITTED``).
- Grants without a contact_email are blocked; no session may be issued
  without successful OTP verification.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.integrations.mail_client import get_mail_client
from app.models.magic_link_grant import MagicLinkGrant
from app.models.portal_otp_challenge import PortalOtpChallenge
from app.services.portal_otp_email import otp_verification_email


class OtpSendError(Exception):
    """Raised when the mail transport cannot deliver the OTP email."""


def _generate_code() -> str:
    """Generate a 6-digit code using the OS CSPRNG (``secrets`` module)."""
    return f"{secrets.randbelow(1_000_000):06d}"


def _hmac_code(code: str, secret: str) -> str:
    """HMAC-SHA256 of ``code`` keyed by ``secret``. Returns 64-char hex."""
    return hmac.new(
        secret.encode("utf-8"),
        code.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def _utcnow() -> datetime:
    return datetime.now(UTC)


def create_challenge(grant: MagicLinkGrant, db: Session) -> PortalOtpChallenge:
    """Create (and persist) a new OTP challenge for ``grant``, send the email.

    - Invalidates any previous live challenges for this grant (C.5).
    - Enforces the 60-second resend cooldown across replicas via ``last_sent_at`` (C.4).
    - Binds the challenge to the grant via ``grant_id`` (C.6).
    - Raises ``OtpSendError`` if the mail transport cannot deliver the message (C.12).
    """
    settings = get_settings()
    now = _utcnow()

    # --- Resend cooldown (C.4): reject if a challenge was sent too recently ---
    cooldown = timedelta(seconds=settings.portal_otp_resend_cooldown_seconds)
    stmt_active = (
        select(PortalOtpChallenge)
        .where(
            PortalOtpChallenge.grant_id == grant.id,
            PortalOtpChallenge.used.is_(False),
            PortalOtpChallenge.expires_at > now,
            PortalOtpChallenge.last_sent_at.isnot(None),
            PortalOtpChallenge.last_sent_at > now - cooldown,
        )
        .order_by(PortalOtpChallenge.created_at.desc())
        .limit(1)
    )
    recent = db.scalar(stmt_active)
    if recent is not None:
        raise OtpSendError("resend_cooldown")

    # --- Invalidate all previous live challenges for this grant (C.5) ---
    stmt_prev = select(PortalOtpChallenge).where(
        PortalOtpChallenge.grant_id == grant.id,
        PortalOtpChallenge.used.is_(False),
    )
    for prev in db.scalars(stmt_prev):
        prev.used = True
    db.flush()

    # --- Generate code and persist the new challenge ---
    code = _generate_code()
    otp_hash = _hmac_code(code, settings.portal_otp_hmac_secret)
    challenge = PortalOtpChallenge(
        grant_id=grant.id,
        challenge_token=str(uuid.uuid4()),
        otp_hash=otp_hash,
        attempt_count=0,
        used=False,
        created_at=now,
        expires_at=now + timedelta(minutes=settings.portal_otp_validity_minutes),
        last_sent_at=None,
    )
    db.add(challenge)
    db.flush()  # assign id before email attempt

    # --- Send OTP email (C.11, C.12) ---
    subject, html_body = otp_verification_email(
        otp_code=code,
        contact_name=grant.contact_name,
        validity_minutes=settings.portal_otp_validity_minutes,
    )
    mail = get_mail_client()
    result = mail.send(
        to=grant.contact_email,
        subject=subject,
        body=html_body,
        content_type="HTML",
    )

    if not result.sent:
        # Non-fatal in SIMULATED mode (DEV/null transport) — the portal
        # gets email_sent=False so it can display an appropriate message.
        # For any other non-sent outcome (FAILED, BLOCKED, DISABLED) we
        # surface the failure without issuing a usable challenge.
        from mail_client_py.transport import MailOutcome

        if result.outcome not in (MailOutcome.SIMULATED,):
            # Rollback the new challenge — do not let the client retry
            # immediately against a challenge whose code was never delivered.
            challenge.used = True
            db.flush()
            raise OtpSendError(result.outcome.value)

    challenge.last_sent_at = now
    db.flush()
    return challenge


def verify_otp(
    challenge_token: str,
    code: str,
    grant_id: int,
    db: Session,
) -> tuple[bool, str]:
    """Verify ``code`` against the challenge identified by ``challenge_token``.

    Binds the lookup to ``grant_id`` so a challenge cannot be used across
    different grants even if the token were somehow guessed (C.6).

    Returns ``(True, "")`` on success, ``(False, reason)`` on failure.
    ``reason`` is one of: "not_found", "expired", "already_used",
    "max_attempts", "invalid_code".

    Uses constant-time comparison (``hmac.compare_digest``) to prevent
    timing-based code enumeration (C.3).
    """
    settings = get_settings()
    stmt = select(PortalOtpChallenge).where(
        PortalOtpChallenge.challenge_token == challenge_token,
        PortalOtpChallenge.grant_id == grant_id,
    )
    challenge: PortalOtpChallenge | None = db.scalar(stmt)

    if challenge is None:
        return False, "not_found"
    if challenge.used:
        return False, "already_used"
    if not challenge.is_valid:
        return False, "expired"
    if challenge.attempt_count >= settings.portal_otp_max_attempts:
        challenge.used = True
        db.flush()
        return False, "max_attempts"

    expected_hash = _hmac_code(code.strip(), settings.portal_otp_hmac_secret)
    if not hmac.compare_digest(challenge.otp_hash, expected_hash):
        challenge.attempt_count += 1
        if challenge.attempt_count >= settings.portal_otp_max_attempts:
            challenge.used = True
        db.flush()
        return False, "invalid_code"

    challenge.used = True
    db.flush()
    return True, ""


def mask_email(email: str) -> str:
    """Return a masked version: ``p***@client.com``."""
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    visible = local[0] if local else "*"
    return f"{visible}***@{domain}"
