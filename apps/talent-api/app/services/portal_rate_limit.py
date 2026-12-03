"""Database-backed rate limiting for the unauthenticated portal auth endpoints.

Counters live in ``portal_auth_rate_events`` so every replica shares them and
a restart does not reset them. Each call records its event and commits before
counting, so a rejected call still consumes budget and concurrent callers can
only over-count (fail closed), never under-count.
"""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.portal_auth_rate_event import PortalAuthRateEvent

_RETENTION = timedelta(days=1)


@dataclass(frozen=True)
class RateLimit:
    bucket: str
    limit: int
    window_seconds: int


REDEEM_PER_IP = RateLimit("redeem_ip", 20, 60)
VERIFY_PER_IP = RateLimit("verify_ip", 20, 60)
VERIFY_PER_GRANT = RateLimit("verify_grant", 25, 900)
OTP_SEND_PER_GRANT = RateLimit("otp_send_grant", 5, 3600)


def _hash_key(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


def hit(db: Session, rule: RateLimit, key: str) -> bool:
    """Record one event for ``key`` and return True while within the limit."""
    now = datetime.now(UTC)
    key_hash = _hash_key(key)
    db.add(PortalAuthRateEvent(bucket=rule.bucket, key_hash=key_hash, created_at=now))
    if secrets.randbelow(200) == 0:
        db.execute(delete(PortalAuthRateEvent).where(PortalAuthRateEvent.created_at < now - _RETENTION))
    db.commit()
    count = db.scalar(
        select(func.count(PortalAuthRateEvent.id)).where(
            PortalAuthRateEvent.bucket == rule.bucket,
            PortalAuthRateEvent.key_hash == key_hash,
            PortalAuthRateEvent.created_at > now - timedelta(seconds=rule.window_seconds),
        )
    )
    return (count or 0) <= rule.limit
