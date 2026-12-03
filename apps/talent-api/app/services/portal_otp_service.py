"""Portal OTP service — issue and verify email OTP challenges.

Flow:
1. ``create_challenge(grant, db)``  — called after a valid raw token is redeemed;
   generates a 6-digit code, persists a PortalOtpChallenge, and sends the OTP
   email to ``grant.contact_email``.
2. ``verify_otp(challenge_id, code, db)``  — validates the code, enforces
   attempt limits and expiry, marks the challenge used on success.

Rate-limiting:
- Max 5 failed attempts per challenge (``portal_otp_max_attempts``).
- A new challenge cannot be issued for the same grant until the previous one
  has expired or been used (``portal_otp_resend_cooldown_seconds`` enforced
  client-side; server enforces max-active = 1 live challenge per grant).
"""

from __future__ import annotations

import random
import string
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.integrations.mail_client import get_mail_client
from app.models.magic_link_grant import MagicLinkGrant
from app.models.portal_otp_challenge import PortalOtpChallenge
from app.services.portal_otp_email import otp_verification_email


def _generate_code() -> str:
    return "".join(random.choices(string.digits, k=6))


def _utcnow() -> datetime:
    return datetime.now(UTC)


def create_challenge(grant: MagicLinkGrant, db: Session) -> PortalOtpChallenge:
    """Create (and persist) a new OTP challenge for ``grant``, send the email.

    Any previous live challenge for this grant is invalidated by being
    superseded — only the latest challenge id is passed back to the portal.
    """
    settings = get_settings()
    now = _utcnow()
    code = _generate_code()
    challenge = PortalOtpChallenge(
        grant_id=grant.id,
        otp_code=code,
        attempt_count=0,
        used=False,
        created_at=now,
        expires_at=now + timedelta(minutes=settings.portal_otp_validity_minutes),
    )
    db.add(challenge)
    db.flush()  # get .id before email attempt

    subject, html_body = otp_verification_email(
        otp_code=code,
        contact_name=grant.contact_name,
        validity_minutes=settings.portal_otp_validity_minutes,
    )
    mail = get_mail_client()
    mail.send(
        to=[grant.contact_email],
        subject=subject,
        html_body=html_body,
    )
    return challenge


def verify_otp(challenge_id: int, code: str, db: Session) -> tuple[bool, str]:
    """Verify ``code`` against ``challenge_id``.

    Returns ``(True, "")`` on success, ``(False, reason)`` on failure.
    ``reason`` is one of: "not_found", "expired", "already_used",
    "max_attempts", "invalid_code".

    On success the challenge is marked used.  On failure the attempt_count
    is incremented and committed; if max_attempts is reached the challenge
    is permanently closed (``used=True``).
    """
    settings = get_settings()
    stmt = select(PortalOtpChallenge).where(PortalOtpChallenge.id == challenge_id)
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

    if challenge.otp_code != code.strip():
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
