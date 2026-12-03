"""Portal OTP service — issue and verify email OTP challenges.

- Codes come from the OS CSPRNG and are stored only as HMAC-SHA256 digests
  keyed by ``portal_otp_hmac_secret``; comparison is constant-time.
- The resend cooldown is claimed with a conditional UPDATE on the grant row,
  so it holds across replicas and restarts.
- Issuing a challenge invalidates every earlier live challenge for the grant.
- Attempt counting and consumption are single conditional UPDATEs: under
  concurrent submissions at most one verification can succeed, and a
  challenge can never exceed its attempt budget.
- The challenge is only usable once the mail transport reports SUBMITTED
  (or SIMULATED in a null-transport environment, which callers surface as
  ``email_sent=False``). Any other outcome invalidates it and raises.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from mail_client_py.transport import MailOutcome
from sqlalchemy import and_, or_, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.integrations.mail_client import get_mail_client
from app.models.magic_link_grant import MagicLinkGrant
from app.models.portal_otp_challenge import PortalOtpChallenge
from app.services import portal_rate_limit
from app.services.portal_otp_email import otp_verification_email

logger = logging.getLogger(__name__)


class OtpSendError(Exception):
    """The OTP could not be issued: ``resend_cooldown``, ``send_limit`` or a
    non-delivered mail outcome (``DISABLED``/``BLOCKED``/``FAILED``)."""


@dataclass(frozen=True)
class IssuedChallenge:
    challenge: PortalOtpChallenge
    outcome: MailOutcome

    @property
    def email_sent(self) -> bool:
        return self.outcome is MailOutcome.SUBMITTED


def _generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def _hmac_code(code: str, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), code.encode("utf-8"), hashlib.sha256).hexdigest()


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _claim_send_slot(grant: MagicLinkGrant, db: Session, now: datetime, cooldown: timedelta) -> bool:
    result = db.execute(
        update(MagicLinkGrant)
        .where(
            MagicLinkGrant.id == grant.id,
            or_(
                MagicLinkGrant.otp_last_sent_at.is_(None),
                MagicLinkGrant.otp_last_sent_at <= now - cooldown,
            ),
        )
        .values(otp_last_sent_at=now)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount == 1


def create_challenge(grant: MagicLinkGrant, db: Session) -> IssuedChallenge:
    settings = get_settings()
    now = _utcnow()
    previous_sent_at = grant.otp_last_sent_at

    if not _claim_send_slot(grant, db, now, timedelta(seconds=settings.portal_otp_resend_cooldown_seconds)):
        db.rollback()
        raise OtpSendError("resend_cooldown")
    db.commit()

    if not portal_rate_limit.hit(db, portal_rate_limit.OTP_SEND_PER_GRANT, f"grant:{grant.id}"):
        raise OtpSendError("send_limit")

    db.execute(
        update(PortalOtpChallenge)
        .where(PortalOtpChallenge.grant_id == grant.id, PortalOtpChallenge.used.is_(False))
        .values(used=True)
        .execution_options(synchronize_session=False)
    )

    code = _generate_code()
    challenge = PortalOtpChallenge(
        grant_id=grant.id,
        challenge_token=str(uuid.uuid4()),
        otp_hash=_hmac_code(code, settings.portal_otp_hmac_secret),
        attempt_count=0,
        used=False,
        created_at=now,
        expires_at=now + timedelta(minutes=settings.portal_otp_validity_minutes),
        last_sent_at=None,
    )
    db.add(challenge)
    db.flush()

    subject, html_body = otp_verification_email(
        otp_code=code,
        contact_name=grant.contact_name,
        validity_minutes=settings.portal_otp_validity_minutes,
    )
    result = get_mail_client().send(
        to=grant.contact_email,
        subject=subject,
        body=html_body,
        content_type="HTML",
        correlation_id=f"talent-otp-{challenge.challenge_token}",
    )
    del code

    if result.outcome not in (MailOutcome.SUBMITTED, MailOutcome.SIMULATED):
        challenge.used = True
        # Nothing reached the recipient, so this attempt must not hold the
        # resend cooldown; only release the claim this call made.
        db.execute(
            update(MagicLinkGrant)
            .where(MagicLinkGrant.id == grant.id, MagicLinkGrant.otp_last_sent_at == now)
            .values(otp_last_sent_at=previous_sent_at)
            .execution_options(synchronize_session=False)
        )
        db.commit()
        logger.warning(
            "Portal OTP not delivered: outcome=%s grant=%s correlation_id=%s",
            result.outcome.value, grant.public_id, result.correlation_id,
        )
        raise OtpSendError(result.outcome.value)

    challenge.last_sent_at = now
    db.commit()
    logger.info(
        "Portal OTP issued: outcome=%s grant=%s correlation_id=%s",
        result.outcome.value, grant.public_id, result.correlation_id,
    )
    return IssuedChallenge(challenge=challenge, outcome=result.outcome)


def verify_otp(challenge_token: str, code: str, grant_id: int, db: Session) -> tuple[bool, str]:
    """Return ``(True, "")`` when ``code`` matches a live challenge for this
    grant and this call is the one that consumed it; otherwise
    ``(False, reason)``."""
    settings = get_settings()
    max_attempts = settings.portal_otp_max_attempts
    now = _utcnow()

    challenge = db.scalar(
        select(PortalOtpChallenge).where(
            PortalOtpChallenge.challenge_token == challenge_token,
            PortalOtpChallenge.grant_id == grant_id,
        )
    )
    if challenge is None:
        return False, "not_found"

    live = and_(
        PortalOtpChallenge.id == challenge.id,
        PortalOtpChallenge.used.is_(False),
        PortalOtpChallenge.attempt_count < max_attempts,
        PortalOtpChallenge.expires_at > now,
    )

    expected = _hmac_code(code.strip(), settings.portal_otp_hmac_secret)
    if hmac.compare_digest(challenge.otp_hash, expected):
        consumed = db.execute(
            update(PortalOtpChallenge).where(live).values(used=True)
            .execution_options(synchronize_session=False)
        )
        db.commit()
        return (True, "") if consumed.rowcount == 1 else (False, "already_used")

    db.execute(
        update(PortalOtpChallenge)
        .where(live)
        .values(attempt_count=PortalOtpChallenge.attempt_count + 1)
        .execution_options(synchronize_session=False)
    )
    db.execute(
        update(PortalOtpChallenge)
        .where(PortalOtpChallenge.id == challenge.id, PortalOtpChallenge.attempt_count >= max_attempts)
        .values(used=True)
        .execution_options(synchronize_session=False)
    )
    db.commit()
    return False, "invalid_code"


def mask_email(email: str) -> str:
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    return f"{local[0] if local else '*'}***@{domain}"
