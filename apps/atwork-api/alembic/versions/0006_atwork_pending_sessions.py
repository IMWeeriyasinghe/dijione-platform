"""previous-day sessions awaiting a correction

Revision ID: 0006_atwork_pending_sessions
Revises: 0005_atwork_bp_role
Create Date: 2026-12-02 00:00:00.000000

Adds the ``PENDING_CORRECTION`` session status and ``pending_correction_at``. A previous
workday's open session moves to this status when its owner asks for a check-out time, so
the next workday is not blocked. Its official check-out stays empty until the correction
is approved. The one-OPEN-session index is unchanged.

Downgrade refuses while any pending session exists: older code would count its time as
worked and could block later corrections.
"""

import sqlalchemy as sa

from alembic import op

revision = "0006_atwork_pending_sessions"
down_revision = "0005_atwork_bp_role"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("attendance_sessions") as batch:
        # PENDING_CORRECTION (18 characters) does not fit the original VARCHAR(16).
        batch.alter_column("status", existing_type=sa.String(16), type_=sa.String(32), existing_nullable=False)
        batch.add_column(sa.Column("pending_correction_at", sa.DateTime(timezone=True), nullable=True))
        batch.drop_constraint("ck_attendance_sessions_status", type_="check")
        batch.create_check_constraint(
            "ck_attendance_sessions_status", "status IN ('OPEN', 'PENDING_CORRECTION', 'COMPLETED')"
        )
        batch.create_check_constraint(
            "ck_attendance_sessions_pending_no_checkout",
            "status <> 'PENDING_CORRECTION' OR (check_out_at IS NULL AND pending_correction_at IS NOT NULL)",
        )


def downgrade() -> None:
    pending = op.get_bind().scalar(
        sa.text("SELECT COUNT(*) FROM attendance_sessions WHERE status = 'PENDING_CORRECTION'")
    )
    if pending:
        raise RuntimeError(
            f"{pending} session(s) are awaiting a correction. Resolve them before downgrading; "
            "never edit these rows to make a rollback possible."
        )
    with op.batch_alter_table("attendance_sessions") as batch:
        batch.drop_constraint("ck_attendance_sessions_pending_no_checkout", type_="check")
        batch.drop_constraint("ck_attendance_sessions_status", type_="check")
        batch.create_check_constraint("ck_attendance_sessions_status", "status IN ('OPEN', 'COMPLETED')")
        batch.drop_column("pending_correction_at")
        batch.alter_column("status", existing_type=sa.String(32), type_=sa.String(16), existing_nullable=False)
