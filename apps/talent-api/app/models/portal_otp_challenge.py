from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class PortalOtpChallenge(Base):
    """Short-lived OTP challenge issued during magic-link portal access.

    ``challenge_token`` (UUID string) is the only identifier exposed to
    external clients — the integer ``id`` is never returned.  ``otp_hash``
    stores an HMAC-SHA256 hex digest; the plaintext code is never persisted.
    """

    __tablename__ = "portal_otp_challenges"
    __table_args__ = (UniqueConstraint("challenge_token", name="uq_portal_otp_challenges_challenge_token"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    grant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("magic_link_grants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # UUID string — unpredictable external identifier, never the integer pk.
    challenge_token: Mapped[str] = mapped_column(String(36), nullable=False)
    # HMAC-SHA256 of the 6-digit code keyed by portal_otp_hmac_secret.
    otp_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # Timestamp of the last email dispatch — enforces 60-second resend cooldown.
    last_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    grant: Mapped[MagicLinkGrant] = relationship("MagicLinkGrant", back_populates="otp_challenges")  # noqa: F821

    @property
    def is_valid(self) -> bool:
        return not self.used and datetime.now(UTC) < self.expires_at
