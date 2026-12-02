"""A reminder email is never sent twice: only a definite non-delivery is retried."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from mail_client_py import InternalAllowlistPolicy, MailClient, MailOutcome, MailResult, NullMailTransport
from sqlalchemy import select

from app.core.config import Settings
from app.db.session import SessionLocal
from app.models.attendance import AttendanceSession
from app.models.corrections import AttendanceEmployee
from app.models.notifications import NotificationOutbox
from app.models.reminders import AtworkReminderEmailSent, AtworkReminderWatermark
from app.services import notifications as svc
from app.services.attendance_policy import AttendancePolicy
from app.services.reminder_email_templates import render_stage1_email, render_stage2_email, render_stage3_email

POLICY = AttendancePolicy(business_time_zone="Asia/Colombo", missed_checkout_hours=12)
NOW = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)
USER = 70


def result(outcome: MailOutcome, *, not_sent: bool = False) -> MailResult:
    return MailResult(correlation_id="c", outcome=outcome, sent=outcome is MailOutcome.SUBMITTED, not_sent=not_sent)


SUBMITTED = result(MailOutcome.SUBMITTED)
REJECTED = result(MailOutcome.FAILED, not_sent=True)
UNKNOWN = result(MailOutcome.FAILED)


class FakeMail:
    def __init__(self, answer, before=None) -> None:
        self.answer, self.before, self.calls = answer, before, 0

    def send(self, **_kwargs):
        self.calls += 1
        if self.before:
            self.before()
        if isinstance(self.answer, BaseException):
            raise self.answer
        return self.answer


@pytest.fixture()
def session_id(db) -> str:
    db.add(AtworkReminderWatermark(id=1, watermark_at=NOW - timedelta(days=2)))
    db.add(AttendanceEmployee(platform_user_id=USER, full_name="Test Person", email="tester@example.com"))
    item = AttendanceSession(
        platform_user_id=USER,
        work_mode="OFFICE",
        status="OPEN",
        check_in_at=NOW - timedelta(hours=11),
        time_zone="Asia/Colombo",
        check_in_request_id="delivery-safety",
        created_by_user_id=USER,
        updated_by_user_id=USER,
    )
    db.add(item)
    db.commit()
    return item.id


def stored() -> AtworkReminderEmailSent:
    with SessionLocal() as other:
        return other.scalars(select(AtworkReminderEmailSent)).one()


def run(db, mail, now=NOW):
    return svc.enqueue_scheduled(db, POLICY, now, mail)


def test_the_claim_is_saved_as_not_resendable_before_sending(db, session_id):
    seen = []
    run(db, FakeMail(SUBMITTED, before=lambda: seen.append(stored().status)))
    assert seen == ["FAILED"]
    assert stored().status == "SENT"


def test_a_crash_while_sending_never_causes_a_second_email(db, session_id):
    with pytest.raises(KeyboardInterrupt):
        run(db, FakeMail(KeyboardInterrupt()))
    db.rollback()
    again = FakeMail(SUBMITTED)
    run(db, again, NOW + timedelta(minutes=30))
    assert (again.calls, stored().status) == (0, "FAILED")


@pytest.mark.parametrize("answer", [UNKNOWN, RuntimeError("connection dropped")])
def test_an_unknown_outcome_is_never_retried(db, session_id, answer):
    run(db, FakeMail(answer))
    again = FakeMail(SUBMITTED)
    run(db, again, NOW + timedelta(minutes=30))
    assert (again.calls, stored().status) == (0, "FAILED")


def test_a_definite_rejection_is_retried_after_the_delay(db, session_id):
    run(db, FakeMail(REJECTED))
    assert (stored().status, stored().attempts) == ("PENDING", 1)
    early = FakeMail(SUBMITTED)
    run(db, early, NOW + timedelta(seconds=30))
    assert early.calls == 0
    due = FakeMail(SUBMITTED)
    run(db, due, NOW + timedelta(minutes=5))
    assert (due.calls, stored().status) == (1, "SENT")


def test_rejections_stop_after_the_attempt_limit(db, session_id):
    run(db, FakeMail(REJECTED))
    row = db.scalars(select(AtworkReminderEmailSent)).one()
    row.attempts = svc.MAX_ATTEMPTS - 1
    db.commit()
    run(db, FakeMail(REJECTED), NOW + timedelta(minutes=5))
    assert (stored().status, stored().attempts) == ("FAILED", svc.MAX_ATTEMPTS)


def test_two_jobs_retrying_the_same_email_send_it_once(db, session_id):
    run(db, FakeMail(REJECTED))
    later = NOW + timedelta(minutes=5)
    second = FakeMail(SUBMITTED)

    def other_job():
        with SessionLocal() as other:
            svc._retry_pending_emails(other, second, POLICY, later)

    first = FakeMail(SUBMITTED, before=other_job)
    svc._retry_pending_emails(db, first, POLICY, later)
    assert (first.calls, second.calls, stored().status) == (1, 0, "SENT")


def test_a_job_with_an_outdated_list_cannot_claim_the_email_again(db, session_id):
    run(db, FakeMail(REJECTED))
    row = db.scalars(select(AtworkReminderEmailSent)).one()
    assert row.status == "PENDING"  # this job has read the row
    with SessionLocal() as other:
        assert svc._claim_retry(other, row.id) is True
    assert svc._claim_retry(db, row.id) is False


@pytest.mark.parametrize("allowlist", [["tester@example.com"], []])
def test_simulated_and_blocked_mail_is_final_and_never_counted_as_sent(db, session_id, allowlist):
    mail = MailClient(transport=NullMailTransport(), policy=InternalAllowlistPolicy(allowlist))
    assert run(db, mail)["email_sent"] == 0
    assert (stored().status, stored().sent_at) == ("FAILED", None)
    assert run(db, mail, NOW + timedelta(minutes=30))["email_retried"] == 0


def test_losing_a_claim_race_keeps_other_queued_work(db, session_id, monkeypatch):
    with SessionLocal() as other:
        other.add(AtworkReminderEmailSent(session_id=session_id, stage=1, recipient_email="x@example.com", status="SENT"))
        other.commit()
    svc.enqueue(db, "unrelated", "TEST", "Title", "Body", "/atwork", user_id=USER)
    db.flush()
    real_scalar = db.scalar
    # The first look finds nothing, as it would just before another job saves its claim.
    monkeypatch.setattr(db, "scalar", lambda *a, **k: None)
    assert svc._claim_email(db, session_id, 1, "tester@example.com") is None
    monkeypatch.setattr(db, "scalar", real_scalar)
    db.commit()
    assert db.scalar(select(NotificationOutbox.id).where(NotificationOutbox.dedupe_key == "unrelated"))


def test_reminders_never_check_anyone_out(db, session_id):
    for hours in (0, 2, 14):
        run(db, FakeMail(SUBMITTED), NOW + timedelta(hours=hours))
    db.expire_all()
    item = db.get(AttendanceSession, session_id)
    assert (item.status, item.check_out_at) == ("OPEN", None)


def test_names_are_escaped_in_every_email():
    common = {
        "employee_name": '<img src=x onerror="alert(1)"> & Co',
        "check_in_at": NOW,
        "zone": ZoneInfo("Asia/Colombo"),
        "zone_name": "Asia/Colombo",
        "app_url": "https://example.com",
    }
    for _subject, html in (
        render_stage1_email(**common),
        render_stage2_email(**common, threshold_hours=12),
        render_stage3_email(**common),
    ):
        assert "<img" not in html
        assert "&lt;img src=x onerror=&quot;alert(1)&quot;&gt; &amp; Co" in html


def test_the_default_graph_address_includes_the_api_version(monkeypatch):
    monkeypatch.delenv("GRAPH_BASE_URL", raising=False)
    assert Settings(_env_file=None).graph_base_url == "https://graph.microsoft.com/v1.0"
