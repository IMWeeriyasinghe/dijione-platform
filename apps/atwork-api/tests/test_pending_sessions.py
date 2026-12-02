# ruff: noqa: F811  (the clock fixture is imported from the corrections tests)
"""Previous-day sessions awaiting a correction (PENDING_CORRECTION)."""

from datetime import timedelta

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.models.attendance import AttendanceEvent, AttendanceSession
from tests.test_corrections_management import MGR, A, C, M, amend, clock, hdr, post, rid  # noqa: F401

USER = 7


@pytest.fixture()
def enabled(monkeypatch):
    monkeypatch.setattr(get_settings(), "pending_sessions_enabled", True)


def check_in(client, user=USER):
    return post(client, f"{A}/check-in", hdr(user), work_mode="OFFICE", client_request_id=rid())


def forgotten_session(client, clock):
    """Checked in yesterday morning and never checked out; now it is the next morning."""
    sid = check_in(client).json()["session"]["id"]
    start = clock.value
    clock.advance(hours=24)
    return sid, start


def request_checkout(client, sid, start, hours=8):
    return amend(client, sid, check_out_at=(start + timedelta(hours=hours)).isoformat())


def status(client, user=USER):
    return client.get(f"{A}/status", headers=hdr(user)).json()


def test_off_by_default_keeps_the_session_open(api_client, clock, db):
    sid, start = forgotten_session(api_client, clock)
    assert request_checkout(api_client, sid, start).status_code == 201
    assert db.get(AttendanceSession, sid).status == "OPEN"
    assert check_in(api_client).json()["code"] == "ALREADY_CHECKED_IN"
    assert status(api_client)["pending_sessions"] == []


def test_checkout_request_frees_the_next_workday(api_client, clock, db, enabled):
    sid, start = forgotten_session(api_client, clock)
    assert status(api_client)["previous_session_check_out_available"] is True
    r = request_checkout(api_client, sid, start)
    assert r.status_code == 201 and r.json()["status"] == "PENDING"

    db.expire_all()
    session = db.get(AttendanceSession, sid)
    assert session.status == "PENDING_CORRECTION"
    assert session.check_out_at is None  # the official check-out waits for approval
    assert session.pending_correction_at is not None
    pending = status(api_client)["pending_sessions"]
    assert [p["session_id"] for p in pending] == [sid] and pending[0]["correction_state"] == "PENDING"
    actions = {e.action for e in db.scalars(select(AttendanceEvent).where(AttendanceEvent.session_id == sid))}
    assert "SESSION_PENDING_CORRECTION" in actions

    assert check_in(api_client).status_code == 200


def test_pending_time_counts_nowhere(api_client, clock, enabled):
    sid, start = forgotten_session(api_client, clock)
    request_checkout(api_client, sid, start)
    day = start.date().isoformat()
    history = api_client.get(f"{A}/history", params={"date_from": day, "date_to": day}, headers=hdr()).json()
    assert [x["status"] for x in history["sessions"]] == ["PENDING_CORRECTION"]  # still listed
    assert all(d["gross_seconds"] == 0 and d["provisional_seconds"] == 0 for d in history["daily_totals"])


def test_approval_completes_the_session_and_is_not_stale(api_client, clock, db, enabled):
    sid, start = forgotten_session(api_client, clock)
    request = request_checkout(api_client, sid, start).json()
    done = post(api_client, f"{M}/corrections/{request['id']}/approve", MGR, note="ok")
    assert done.status_code == 200, done.json()
    db.expire_all()
    session = db.get(AttendanceSession, sid)
    assert session.status == "COMPLETED"
    assert session.check_out_at.replace(tzinfo=start.tzinfo) == start + timedelta(hours=8)
    assert status(api_client)["pending_sessions"] == []


def test_rejection_never_reopens_and_blocks_the_next_check_in(api_client, clock, db, enabled):
    sid, start = forgotten_session(api_client, clock)
    request = request_checkout(api_client, sid, start).json()
    rejected = post(api_client, f"{M}/corrections/{request['id']}/reject", MGR, reason="Wrong time")
    assert rejected.status_code == 200
    db.expire_all()
    assert db.get(AttendanceSession, sid).status == "PENDING_CORRECTION"
    assert status(api_client)["pending_sessions"][0]["correction_state"] == "NEEDS_RESUBMIT"
    assert check_in(api_client).json()["code"] == "PREVIOUS_SESSION_UNRESOLVED"

    assert request_checkout(api_client, sid, start, hours=7).status_code == 201
    assert check_in(api_client).status_code == 200


def test_rejection_after_the_next_check_in_does_not_touch_the_current_session(api_client, clock, db, enabled):
    sid, start = forgotten_session(api_client, clock)
    request = request_checkout(api_client, sid, start).json()
    current = check_in(api_client).json()["session"]["id"]
    post(api_client, f"{M}/corrections/{request['id']}/reject", MGR, reason="Wrong time")
    db.expire_all()
    assert db.get(AttendanceSession, current).status == "OPEN"
    assert status(api_client)["state"] == "WORKING"


def test_withdrawal_keeps_the_session_pending(api_client, clock, db, enabled):
    sid, start = forgotten_session(api_client, clock)
    request = request_checkout(api_client, sid, start).json()
    assert post(api_client, f"{C}/{request['id']}/withdraw").status_code == 200
    db.expire_all()
    assert db.get(AttendanceSession, sid).status == "PENDING_CORRECTION"
    assert check_in(api_client).json()["code"] == "PREVIOUS_SESSION_UNRESOLVED"


def test_replacement_needs_a_check_out(api_client, clock, enabled):
    sid, start = forgotten_session(api_client, clock)
    request = request_checkout(api_client, sid, start).json()
    post(api_client, f"{C}/{request['id']}/withdraw")
    r = amend(api_client, sid, work_mode="REMOTE")
    assert r.status_code == 422


def test_reservation_blocks_overlapping_corrections_even_after_rejection(api_client, clock, enabled):
    sid, start = forgotten_session(api_client, clock)
    request = request_checkout(api_client, sid, start, hours=9).json()
    post(api_client, f"{M}/corrections/{request['id']}/reject", MGR, reason="Wrong time")
    overlapping = post(
        api_client,
        C,
        work_mode="OFFICE",
        check_in_at=(start + timedelta(hours=8)).isoformat(),
        check_out_at=(start + timedelta(hours=10)).isoformat(),
        reason="Second session",
        client_request_id=rid(),
    )
    assert overlapping.json()["code"] == "SESSION_OVERLAP"


def test_same_day_session_is_not_made_pending(api_client, clock, db, enabled):
    sid = check_in(api_client).json()["session"]["id"]
    start = clock.value
    clock.advance(hours=3)
    assert status(api_client)["previous_session_check_out_available"] is False
    request_checkout(api_client, sid, start, hours=2)
    db.expire_all()
    assert db.get(AttendanceSession, sid).status == "OPEN"


def test_missed_checkout_report_shows_real_status_with_frozen_time(api_client, clock, enabled):
    sid, start = forgotten_session(api_client, clock)
    request_checkout(api_client, sid, start)
    clock.advance(hours=30)
    items = api_client.get(f"{M}/reports/missed-checkouts", headers=MGR).json()["items"]
    row = next(r for r in items if r["session_id"] == sid)
    assert row["status"] == "PENDING_CORRECTION"
    assert row["open_seconds"] == 24 * 3600  # stopped when the session became pending
    assert row["break_open"] is False


def test_pending_sessions_get_no_reminders(db):
    """A session awaiting a correction is never reminded, at any stage; nothing checks anyone out."""
    from datetime import UTC, datetime

    from app.models.corrections import AttendanceEmployee
    from app.services import notifications
    from app.services.attendance_policy import AttendancePolicy
    from tests.test_staged_reminders import _null_mail, _watermark

    now = datetime.now(UTC).replace(microsecond=0)
    _watermark(db, now - timedelta(hours=72))
    db.add(AttendanceEmployee(platform_user_id=USER, full_name="User", email="test@example.com"))
    session = AttendanceSession(
        platform_user_id=USER, work_mode="OFFICE", status="PENDING_CORRECTION", check_in_at=now - timedelta(hours=30),
        pending_correction_at=now - timedelta(hours=6), time_zone="Asia/Colombo", check_in_request_id="r-pending",
        created_by_user_id=USER, updated_by_user_id=USER, version=1,
    )
    db.add(session)
    db.commit()
    policy = AttendancePolicy(business_time_zone="Asia/Colombo")
    mail = _null_mail()
    result = notifications._enqueue_staged_reminders(db, policy, now, mail, now - timedelta(hours=72))
    assert (result["stage1"], result["stage2"], result["stage3"]) == (0, 0, 0)
    mail.send.assert_not_called()
    db.expire_all()
    assert db.get(AttendanceSession, session.id).check_out_at is None
