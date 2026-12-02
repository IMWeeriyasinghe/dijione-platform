import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

SERVICE_ROOT = Path(__file__).resolve().parents[1]
TABLES = {
    "attendance_sessions",
    "attendance_breaks",
    "attendance_events",
    "attendance_employees",
    "correction_requests",
    "atwork_settings",
}


def alembic(url, *args):
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=SERVICE_ROOT,
        env={**os.environ, "DATABASE_URL": url},
        capture_output=True,
        text=True,
    )


def test_upgrade_constraints_downgrade_and_reupgrade(tmp_path):
    url = f"sqlite:///{tmp_path / 'migration.db'}"
    heads = alembic(url, "heads")
    assert heads.stdout.split() == ["0006_atwork_pending_sessions", "(head)"]
    up = alembic(url, "upgrade", "head")
    assert up.returncode == 0, up.stderr
    engine = create_engine(url)
    assert TABLES <= set(inspect(engine).get_table_names())

    insert = text(
        "INSERT INTO attendance_sessions (id, platform_user_id, work_mode, status, check_in_at, time_zone, check_in_request_id,"
        " created_by_user_id, updated_by_user_id, version, created_at, updated_at)"
        " VALUES (:id, 1, 'OFFICE', 'OPEN', '2026-11-09', 'Asia/Colombo', :id, 1, 1, 1, '2026-11-09', '2026-11-09')"
    )
    with engine.begin() as conn:
        conn.execute(insert, {"id": "one"})
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.execute(insert, {"id": "two"})
    engine.dispose()

    check = alembic(url, "check")
    assert check.returncode == 0, check.stdout + check.stderr

    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO correction_requests (id, platform_user_id, kind, status, reason, proposed, client_request_id,"
                " version, created_at, updated_at)"
                " VALUES ('c', 1, 'CREATE_MISSING', 'PENDING', 'r', '{}', 'k', 1, '2026', '2026')"
            )
        )
    refused = alembic(url, "downgrade", "0001_atwork_attendance")
    assert refused.returncode != 0 and "Downgrade refused" in refused.stderr
    with engine.begin() as conn:
        conn.execute(text("DELETE FROM correction_requests"))
    engine.dispose()

    down = alembic(url, "downgrade", "base")
    assert down.returncode == 0, down.stderr
    assert not TABLES & set(inspect(create_engine(url)).get_table_names())
    assert alembic(url, "upgrade", "head").returncode == 0


def test_pending_sessions_migration_refuses_downgrade_while_sessions_await_a_correction(tmp_path):
    url = f"sqlite:///{tmp_path / 'pending.db'}"
    assert alembic(url, "upgrade", "head").returncode == 0
    engine = create_engine(url)
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO attendance_sessions (id, platform_user_id, work_mode, status, check_in_at,"
                " pending_correction_at, time_zone, check_in_request_id, created_by_user_id, updated_by_user_id,"
                " version, created_at, updated_at) VALUES ('p1', 1, 'OFFICE', 'PENDING_CORRECTION', '2026-11-09',"
                " '2026-11-10', 'Asia/Colombo', 'p1', 1, 1, 1, '2026-11-09', '2026-11-09')"
            )
        )
        # A pending session can never carry an official check-out.
        with pytest.raises(IntegrityError):
            with conn.begin_nested():
                conn.execute(text("UPDATE attendance_sessions SET check_out_at = '2026-11-10' WHERE id = 'p1'"))
    down = alembic(url, "downgrade", "0005_atwork_bp_role")
    assert down.returncode != 0 and "awaiting a correction" in down.stderr
    with engine.begin() as conn:
        conn.execute(text("UPDATE attendance_sessions SET status = 'OPEN', pending_correction_at = NULL"))
    assert alembic(url, "downgrade", "0005_atwork_bp_role").returncode == 0
    assert alembic(url, "upgrade", "head").returncode == 0
