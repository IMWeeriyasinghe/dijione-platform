from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class PortalOtpChallenge(Base):
    """Short-lived OTP challenge issued during magic-link portal access.

    One challenge per redemption attempt.  After ``used=True`` or
    ``expires_at`` passes, the challenge is permanently closed.  Max
    ``attempt_count`` is enforced by ``PortalOtpService`` before persisting.
    """

    __tablename__ = "portal_otp_challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    grant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("magic_link_grants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    otp_code: Mapped[str] = mapped_column(String(6), nullable=False)
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    used: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    grant: Mapped[MagicLinkGrant] = relationship("MagicLinkGrant", back_populates="otp_challenges")  # noqa: F821

    @property
    def is_valid(self) -> bool:
        return not self.used and datetime.now(UTC) < self.expires_at
