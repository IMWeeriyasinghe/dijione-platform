"""Security tests for portal email OTP and Copy Link.

OTP codes are read from the captured outgoing email (a recording mail
transport), never recovered from the stored hash.
"""

from __future__ import annotations

import re
import threading
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from jose import jwt
from mail_client_py import MailClient, ProductionPolicy
from mail_client_py.policy import DisabledPolicy, InternalAllowlistPolicy
from mail_client_py.transport import MailOutcome, MailResult, MailTransport
from sqlalchemy import select

from app.core.config import get_settings
from app.core.rate_limit import redeem_rate_limiter
from app.db.session import SessionLocal
from app.models.magic_link_grant import MagicLinkGrant
from app.models.portal_otp_challenge import PortalOtpChallenge
from app.services import portal_otp_service, portal_rate_limit
from app.services.magic_link_service import MagicLinkService, encrypt_token, generate_raw_token
from tests.conftest import headers_for, make_magic_link_grant

REDEEM = "/api/talent/external/redeem"
VERIFY = "/api/talent/external/verify-otp"
GRANTS = "/api/talent/external/grants"
STAFF = headers_for(900, full_name="TA Member", role="TA_MEMBER")
_CODE = re.compile(r"<strong>(\d{6})</strong>")


class RecordingTransport(MailTransport):
    def __init__(self, outcome: MailOutcome = MailOutcome.SUBMITTED):
        self.outcome = outcome
        self.sent: list[dict] = []

    def send(self, *, to, subject, body, correlation_id, content_type="Text") -> MailResult:
        self.sent.append({"to": to, "subject": subject, "body": body})
        return MailResult(
            correlation_id=correlation_id,
            outcome=self.outcome,
            sent=self.outcome is MailOutcome.SUBMITTED,
        )


@pytest.fixture()
def mailbox(monkeypatch):
    transport = RecordingTransport()
    state = {"policy": ProductionPolicy()}
    monkeypatch.setattr(
        portal_otp_service,
        "get_mail_client",
        lambda: MailClient(transport=transport, policy=state["policy"]),
    )
    transport.state = state
    return transport


def last_code(mailbox: RecordingTransport) -> str:
    match = _CODE.search(mailbox.sent[-1]["body"])
    assert match, "OTP code missing from captured email"
    return match.group(1)


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    redeem_rate_limiter.reset()
    yield
    redeem_rate_limiter.reset()


@pytest.fixture()
def client_abc(db):
    from app.models.client import Client

    c = Client(name="ABC Company", platform_client_id="cli-abc-otp", status="ACTIVE")
    db.add(c)
    db.commit()
    return c


@pytest.fixture()
def client_xyz(db):
    from app.models.client import Client

    c = Client(name="XYZ Company", platform_client_id="cli-xyz-otp", status="ACTIVE")
    db.add(c)
    db.commit()
    return c


def create_link(api_client, client, email="portal@abc.example") -> dict:
    resp = api_client.post(
        GRANTS, headers=STAFF,
        json={"client_id": client.id, "contact_name": "Portal User", "contact_email": email},
    )
    assert resp.status_code == 201
    return resp.json()


def legacy_grant(db, client) -> dict:
    raw, token_hash, prefix = generate_raw_token()
    grant = MagicLinkGrant(
        public_id=f"mlg-legacy-{uuid.uuid4().hex[:8]}", client_id=client.id,
        scope_type="CLIENT_WORKSPACE", contact_email="", contact_name="",
        token_hash=token_hash, token_prefix=prefix, issued_by_user_id=900,
        issued_at=datetime.now(UTC), expires_at=datetime.now(UTC) + timedelta(days=14),
        encrypted_token=None,
    )
    db.add(grant)
    db.commit()
    return {"raw_token": raw, "public_id": grant.public_id}


def redeem(api_client, raw: str):
    return api_client.post(REDEEM, json={"token": raw})


def verify(api_client, raw: str, challenge_token: str, code: str):
    return api_client.post(VERIFY, json={"token": raw, "challenge_token": challenge_token, "otp_code": code})


def expire_cooldown(db, raw: str) -> None:
    grant = db.scalar(select(MagicLinkGrant).where(MagicLinkGrant.token_prefix == raw[:8]))
    grant.otp_last_sent_at = datetime.now(UTC) - timedelta(seconds=61)
    db.commit()


def full_login(api_client, mailbox, raw: str) -> str:
    body = redeem(api_client, raw).json()
    resp = verify(api_client, raw, body["challenge_token"], last_code(mailbox))
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


# --- issuance ---------------------------------------------------------------


def test_redeem_issues_challenge_and_emails_only_the_registered_recipient(api_client, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    resp = api_client.post(REDEEM, json={"token": link["raw_token"], "contact_email": "attacker@evil.example"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "otp_required" and "access_token" not in body
    assert str(uuid.UUID(body["challenge_token"])) == body["challenge_token"]
    assert "challenge_id" not in body
    assert body["masked_email"] == "p***@abc.example"
    assert body["email_sent"] is True
    assert body["expires_in"] == 300 and body["resend_after"] == 60
    assert [m["to"] for m in mailbox.sent] == ["portal@abc.example"]


def test_email_subject_is_fixed_and_never_contains_the_code(api_client, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    redeem(api_client, link["raw_token"])
    code = last_code(mailbox)
    assert mailbox.sent[-1]["subject"] == "DijiTalentFlow – Your verification code"
    assert code not in mailbox.sent[-1]["subject"]
    assert "5 minutes" in mailbox.sent[-1]["body"]


def test_code_is_never_stored_in_plaintext(api_client, db, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    token = redeem(api_client, link["raw_token"]).json()["challenge_token"]
    code = last_code(mailbox)
    row = db.scalar(select(PortalOtpChallenge).where(PortalOtpChallenge.challenge_token == token))
    assert len(row.otp_hash) == 64 and code not in row.otp_hash
    assert not hasattr(row, "otp_code")


def test_codes_come_from_the_csprng(monkeypatch):
    calls = []
    monkeypatch.setattr(portal_otp_service.secrets, "randbelow", lambda n: calls.append(n) or 42)
    assert portal_otp_service._generate_code() == "000042"
    assert calls == [1_000_000]


def test_legacy_link_without_recipient_never_gets_a_challenge_or_session(api_client, db, client_abc, mailbox):
    link = legacy_grant(db, client_abc)
    assert redeem(api_client, link["raw_token"]).status_code == 403
    assert mailbox.sent == []
    assert db.scalar(select(PortalOtpChallenge)) is None


# --- verification -------------------------------------------------------------


def test_correct_code_issues_an_otp_verified_session(api_client, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    session = full_login(api_client, mailbox, link["raw_token"])
    s = get_settings()
    claims = jwt.decode(session, s.external_session_jwt_secret, algorithms=["HS256"],
                        issuer=s.external_session_jwt_issuer)
    assert claims["external"]["otp_verified"] is True
    assert api_client.get("/api/talent/external/dashboard",
                          headers={"Authorization": f"Bearer {session}"}).status_code == 200


def test_incorrect_code_is_rejected(api_client, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    token = redeem(api_client, link["raw_token"]).json()["challenge_token"]
    wrong = "000000" if last_code(mailbox) != "000000" else "111111"
    assert verify(api_client, link["raw_token"], token, wrong).status_code == 401


def test_reused_code_is_rejected(api_client, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    token = redeem(api_client, link["raw_token"]).json()["challenge_token"]
    code = last_code(mailbox)
    assert verify(api_client, link["raw_token"], token, code).status_code == 200
    assert verify(api_client, link["raw_token"], token, code).status_code == 401


def test_expired_code_is_rejected(api_client, db, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    token = redeem(api_client, link["raw_token"]).json()["challenge_token"]
    row = db.scalar(select(PortalOtpChallenge).where(PortalOtpChallenge.challenge_token == token))
    row.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()
    assert verify(api_client, link["raw_token"], token, last_code(mailbox)).status_code == 401


def test_five_wrong_codes_lock_the_challenge_even_for_the_right_code(api_client, db, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    token = redeem(api_client, link["raw_token"]).json()["challenge_token"]
    code = last_code(mailbox)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        assert verify(api_client, link["raw_token"], token, wrong).status_code == 401
    db.expire_all()
    row = db.scalar(select(PortalOtpChallenge).where(PortalOtpChallenge.challenge_token == token))
    assert row.used is True and row.attempt_count == 5
    assert verify(api_client, link["raw_token"], token, code).status_code == 401


def test_challenge_is_bound_to_the_link_that_started_the_flow(api_client, client_abc, mailbox):
    a = create_link(api_client, client_abc, "a@abc.example")
    b = create_link(api_client, client_abc, "b@abc.example")
    token_a = redeem(api_client, a["raw_token"]).json()["challenge_token"]
    code_a = last_code(mailbox)
    # Right challenge and code, presented with a different link: rejected.
    assert verify(api_client, b["raw_token"], token_a, code_a).status_code == 401
    # Another link's challenge with this link's code: rejected.
    token_b = redeem(api_client, b["raw_token"]).json()["challenge_token"]
    assert verify(api_client, a["raw_token"], token_b, code_a).status_code == 401


def test_link_forwarded_to_someone_else_is_useless_without_the_recipients_mailbox(api_client, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    body = redeem(api_client, link["raw_token"]).json()
    assert body["masked_email"] == "p***@abc.example"
    real = last_code(mailbox)
    guesses = [f"{n:06d}" for n in range(5) if f"{n:06d}" != real][:5]
    assert all(verify(api_client, link["raw_token"], body["challenge_token"], g).status_code == 401 for g in guesses)
    assert verify(api_client, link["raw_token"], body["challenge_token"], real).status_code == 401


# --- resend -------------------------------------------------------------------


def test_resend_within_cooldown_is_refused_server_side(api_client, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    assert redeem(api_client, link["raw_token"]).status_code == 200
    second = redeem(api_client, link["raw_token"])
    assert second.status_code == 429 and second.headers["retry-after"] == "60"
    assert len(mailbox.sent) == 1


def test_resend_after_cooldown_cancels_the_previous_code(api_client, db, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    old_token = redeem(api_client, link["raw_token"]).json()["challenge_token"]
    old_code = last_code(mailbox)
    expire_cooldown(db, link["raw_token"])
    new_token = redeem(api_client, link["raw_token"]).json()["challenge_token"]
    assert new_token != old_token
    assert verify(api_client, link["raw_token"], old_token, old_code).status_code == 401
    assert verify(api_client, link["raw_token"], new_token, last_code(mailbox)).status_code == 200


def test_email_flooding_is_capped_per_link(api_client, db, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    statuses = []
    for _ in range(7):
        expire_cooldown(db, link["raw_token"])
        redeem_rate_limiter.reset()
        statuses.append(redeem(api_client, link["raw_token"]).status_code)
    assert statuses[:5] == [200] * 5 and statuses[5:] == [429, 429]
    assert len(mailbox.sent) == 5


def test_concurrent_issuance_sends_exactly_one_email(api_client, db, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    barrier = threading.Barrier(4)
    results = []

    def worker():
        session = SessionLocal()
        try:
            grant = session.scalar(select(MagicLinkGrant).where(MagicLinkGrant.public_id == link["public_id"]))
            barrier.wait()
            try:
                portal_otp_service.create_challenge(grant, session)
                results.append("issued")
            except portal_otp_service.OtpSendError as exc:
                results.append(str(exc))
        finally:
            session.close()

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results.count("issued") == 1, results
    assert len(mailbox.sent) == 1


# --- concurrency and atomic consumption ----------------------------------------


def test_concurrent_verification_in_independent_sessions_succeeds_once(api_client, db, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    token = redeem(api_client, link["raw_token"]).json()["challenge_token"]
    code = last_code(mailbox)
    grant_id = db.scalar(select(MagicLinkGrant.id).where(MagicLinkGrant.public_id == link["public_id"]))
    barrier = threading.Barrier(6)
    outcomes = []

    def worker():
        session = SessionLocal()
        try:
            barrier.wait()
            outcomes.append(portal_otp_service.verify_otp(token, code, grant_id, session)[0])
        finally:
            session.close()

    threads = [threading.Thread(target=worker) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert outcomes.count(True) == 1, outcomes


def test_concurrent_wrong_guesses_never_exceed_the_attempt_budget(api_client, db, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    token = redeem(api_client, link["raw_token"]).json()["challenge_token"]
    code = last_code(mailbox)
    wrong = "000000" if code != "000000" else "111111"
    grant_id = db.scalar(select(MagicLinkGrant.id).where(MagicLinkGrant.public_id == link["public_id"]))
    barrier = threading.Barrier(10)

    def worker():
        session = SessionLocal()
        try:
            barrier.wait()
            portal_otp_service.verify_otp(token, wrong, grant_id, session)
        finally:
            session.close()

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    db.expire_all()
    row = db.scalar(select(PortalOtpChallenge).where(PortalOtpChallenge.challenge_token == token))
    assert row.attempt_count <= 5 and row.used is True
    assert portal_otp_service.verify_otp(token, code, grant_id, db)[0] is False


# --- distributed rate limiting -------------------------------------------------


def test_rate_limit_is_shared_across_replicas_and_survives_restart(db):
    rule = portal_rate_limit.RateLimit("verify_ip", 3, 60)
    replica_a, replica_b = SessionLocal(), SessionLocal()
    try:
        assert portal_rate_limit.hit(replica_a, rule, "ip:203.0.113.9")
        assert portal_rate_limit.hit(replica_b, rule, "ip:203.0.113.9")
    finally:
        replica_a.close()
        replica_b.close()
    restarted = SessionLocal()
    try:
        assert portal_rate_limit.hit(restarted, rule, "ip:203.0.113.9")
        assert not portal_rate_limit.hit(restarted, rule, "ip:203.0.113.9")
        assert portal_rate_limit.hit(restarted, rule, "ip:198.51.100.4")
    finally:
        restarted.close()


def test_verify_is_rate_limited_per_ip_even_when_process_memory_is_cleared(api_client, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    token = redeem(api_client, link["raw_token"]).json()["challenge_token"]
    statuses = []
    for _ in range(22):
        redeem_rate_limiter.reset()
        statuses.append(verify(api_client, link["raw_token"], token, "000000").status_code)
    assert statuses[-1] == 429


def test_client_ip_ignores_spoofed_forwarded_entries():
    from starlette.requests import Request

    from app.api.routes.talent_external import _client_ip

    req = Request({"type": "http", "headers": [(b"x-forwarded-for", b"8.8.4.4, 20.30.40.50, 100.100.0.5, 10.0.0.3")],
                   "client": ("10.0.0.9", 1)})
    assert _client_ip(req) == "20.30.40.50"


# --- delivery outcomes ------------------------------------------------------------


@pytest.mark.parametrize("case", ["failed", "blocked", "disabled"])
def test_undelivered_codes_never_produce_a_usable_challenge(api_client, db, client_abc, mailbox, case):
    if case == "failed":
        mailbox.outcome = MailOutcome.FAILED
    elif case == "blocked":
        mailbox.state["policy"] = InternalAllowlistPolicy(["@dijitalteam.com"])
    else:
        mailbox.state["policy"] = DisabledPolicy()
    link = create_link(api_client, client_abc)
    resp = redeem(api_client, link["raw_token"])
    assert resp.status_code == 503
    assert "challenge_token" not in resp.json()
    db.expire_all()
    assert db.scalar(select(PortalOtpChallenge).where(PortalOtpChallenge.used.is_(False))) is None
    assert mailbox.sent == [] if case != "failed" else len(mailbox.sent) == 1


def test_simulated_delivery_is_reported_as_not_sent(api_client, client_abc, mailbox):
    mailbox.outcome = MailOutcome.SIMULATED
    link = create_link(api_client, client_abc)
    assert redeem(api_client, link["raw_token"]).json()["email_sent"] is False


# --- sessions ---------------------------------------------------------------------


def test_session_without_otp_verification_is_rejected(api_client, db, client_abc):
    grant, _ = make_magic_link_grant(db, client_abc)
    token, _ = MagicLinkService(db).mint_session_jwt(grant)
    resp = api_client.get("/api/talent/external/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 401


def test_pre_otp_session_shape_is_rejected(api_client, db, client_abc):
    grant, _ = make_magic_link_grant(db, client_abc)
    s = get_settings()
    now = datetime.now(UTC)
    legacy = jwt.encode({
        "sub": str(grant.id), "iat": now, "exp": now + timedelta(minutes=30), "iss": s.external_session_jwt_issuer,
        "module_roles": {"talent-flow": {"role": "TALENT_CLIENT", "permissions": ["talent.dashboard.read_own"]}},
        "external": {"grant_id": grant.id},
    }, s.external_session_jwt_secret, algorithm="HS256")
    resp = api_client.get("/api/talent/external/dashboard", headers={"Authorization": f"Bearer {legacy}"})
    assert resp.status_code == 401


def test_expired_session_is_rejected(api_client, db, client_abc):
    grant, _ = make_magic_link_grant(db, client_abc)
    s = get_settings()
    past = datetime.now(UTC) - timedelta(hours=2)
    token = jwt.encode({
        "sub": str(grant.id), "iat": past, "exp": past + timedelta(minutes=45), "iss": s.external_session_jwt_issuer,
        "module_roles": {"talent-flow": {"role": "TALENT_CLIENT", "permissions": ["talent.dashboard.read_own"]}},
        "external": {"grant_id": grant.id, "otp_verified": True},
    }, s.external_session_jwt_secret, algorithm="HS256")
    assert api_client.get("/api/talent/external/dashboard",
                          headers={"Authorization": f"Bearer {token}"}).status_code == 401


@pytest.mark.parametrize("action", ["revoke", "regenerate"])
def test_revoking_or_regenerating_ends_existing_sessions_immediately(api_client, client_abc, mailbox, action):
    link = create_link(api_client, client_abc)
    session = full_login(api_client, mailbox, link["raw_token"])
    auth = {"Authorization": f"Bearer {session}"}
    assert api_client.get("/api/talent/external/dashboard", headers=auth).status_code == 200
    assert api_client.post(f"{GRANTS}/{link['public_id']}/{action}", headers=STAFF).status_code == 200
    assert api_client.get("/api/talent/external/dashboard", headers=auth).status_code == 401
    assert redeem(api_client, link["raw_token"]).status_code == 401


def test_link_expiry_ends_existing_sessions(api_client, db, client_abc, mailbox):
    link = create_link(api_client, client_abc)
    session = full_login(api_client, mailbox, link["raw_token"])
    grant = db.scalar(select(MagicLinkGrant).where(MagicLinkGrant.public_id == link["public_id"]))
    grant.expires_at = datetime.now(UTC) - timedelta(seconds=1)
    db.commit()
    assert api_client.get("/api/talent/external/dashboard",
                          headers={"Authorization": f"Bearer {session}"}).status_code == 401


def test_verified_session_cannot_read_another_clients_request(api_client, db, client_abc, client_xyz, mailbox):
    from app.models.talent_request import TalentRequest

    other = TalentRequest(request_code="TA-XYZ-1", client_id=client_xyz.id, designation="Engineer",
                          description="", required_skills="", seniority="", location="",
                          engagement_type="", notes="", created_by=900)
    db.add(other)
    db.commit()
    link = create_link(api_client, client_abc)
    auth = {"Authorization": f"Bearer {full_login(api_client, mailbox, link['raw_token'])}"}
    assert api_client.get(f"/api/talent/external/requests/{other.id}", headers=auth).status_code == 404
    listed = api_client.get("/api/talent/external/requests", headers=auth).json()
    assert all(r["id"] != other.id for r in listed)


# --- copy link ----------------------------------------------------------------------


def test_copy_link_returns_the_original_url_without_changing_the_grant(api_client, db, client_abc):
    link = create_link(api_client, client_abc)
    before = db.scalar(select(MagicLinkGrant).where(MagicLinkGrant.public_id == link["public_id"]))
    expires, uses = before.expires_at, before.use_count
    resp = api_client.post(f"{GRANTS}/{link['public_id']}/copy-link", headers=STAFF)
    assert resp.status_code == 200
    assert resp.json()["access_url"] == link["access_url"]
    assert "no-store" in resp.headers["cache-control"]
    db.expire_all()
    after = db.scalar(select(MagicLinkGrant).where(MagicLinkGrant.public_id == link["public_id"]))
    assert (after.expires_at, after.use_count, after.token_hash) == (expires, uses, before.token_hash)


def test_copy_link_works_again_in_a_new_staff_session(api_client, client_abc):
    link = create_link(api_client, client_abc)
    later = headers_for(900, full_name="TA Member", role="TA_MEMBER")
    assert api_client.post(f"{GRANTS}/{link['public_id']}/copy-link", headers=later).json()["access_url"] == link["access_url"]


def test_copy_link_is_audited_without_the_token(api_client, client_abc, platform_calls):
    link = create_link(api_client, client_abc)
    api_client.post(f"{GRANTS}/{link['public_id']}/copy-link", headers=STAFF)
    events = [e for e in platform_calls["audit_events"] if e["action"] == "talent.external.link_copied"]
    assert len(events) == 1 and link["raw_token"] not in str(events[0])


def test_copy_link_refuses_expired_and_revoked_links(api_client, db, client_abc):
    raw, token_hash, prefix = generate_raw_token()
    expired = MagicLinkGrant(
        public_id=f"mlg-exp-{uuid.uuid4().hex[:8]}", client_id=client_abc.id, scope_type="CLIENT_WORKSPACE",
        contact_email="x@abc.example", contact_name="", token_hash=token_hash, token_prefix=prefix,
        issued_by_user_id=900, issued_at=datetime.now(UTC) - timedelta(days=20),
        expires_at=datetime.now(UTC) - timedelta(days=1), encrypted_token=encrypt_token(raw),
    )
    db.add(expired)
    db.commit()
    assert api_client.post(f"{GRANTS}/{expired.public_id}/copy-link", headers=STAFF).status_code == 409

    link = create_link(api_client, client_abc)
    api_client.post(f"{GRANTS}/{link['public_id']}/revoke", headers=STAFF)
    assert api_client.post(f"{GRANTS}/{link['public_id']}/copy-link", headers=STAFF).status_code == 409


def test_copy_link_for_unrecoverable_legacy_link_requires_regeneration(api_client, db, client_abc):
    grant, _ = make_magic_link_grant(db, client_abc)
    resp = api_client.post(f"{GRANTS}/{grant.public_id}/copy-link", headers=STAFF)
    assert resp.status_code == 409 and "Regenerate" in resp.json()["detail"]


def test_copy_link_respects_portfolio_scope_and_rejects_portal_sessions(api_client, client_abc, client_xyz, mailbox):
    link = create_link(api_client, client_abc)
    outsider = headers_for(901, full_name="Portfolio TA", role="TA_MEMBER", client_ids=[client_xyz.id])
    assert api_client.post(f"{GRANTS}/{link['public_id']}/copy-link", headers=outsider).status_code == 404
    portal = {"Authorization": f"Bearer {full_login(api_client, mailbox, link['raw_token'])}"}
    assert api_client.post(f"{GRANTS}/{link['public_id']}/copy-link", headers=portal).status_code == 401
    client_user = headers_for(902, full_name="Client", role="TALENT_CLIENT", client_id=client_abc.id)
    assert api_client.post(f"{GRANTS}/{link['public_id']}/copy-link", headers=client_user).status_code == 403


# --- remediation ---------------------------------------------------------------------


def test_legacy_link_is_flagged_and_remediated_only_with_a_recipient(api_client, db, client_abc, mailbox):
    legacy = legacy_grant(db, client_abc)
    rows = {g["public_id"]: g for g in api_client.get(GRANTS, headers=STAFF).json()}
    assert rows[legacy["public_id"]]["needs_remediation"] is True
    assert api_client.post(f"{GRANTS}/{legacy['public_id']}/extend", headers=STAFF,
                           json={"expires_in_days": 30}).status_code == 409
    assert api_client.post(f"{GRANTS}/{legacy['public_id']}/regenerate", headers=STAFF).status_code == 422

    fixed = api_client.post(f"{GRANTS}/{legacy['public_id']}/regenerate", headers=STAFF,
                            json={"contact_email": "owner@abc.example", "contact_name": "Owner"})
    assert fixed.status_code == 200 and "no-store" in fixed.headers["cache-control"]
    new = fixed.json()
    assert new["contact_email"] == "owner@abc.example" and new["needs_remediation"] is False
    assert new["client_id"] == client_abc.id and new["has_recoverable_token"] is True
    full_login(api_client, mailbox, new["raw_token"])
    assert mailbox.sent[-1]["to"] == "owner@abc.example"


def test_regenerate_never_changes_an_existing_recipient(api_client, client_abc):
    link = create_link(api_client, client_abc)
    new = api_client.post(f"{GRANTS}/{link['public_id']}/regenerate", headers=STAFF,
                          json={"contact_email": "someone.else@evil.example"}).json()
    assert new["contact_email"] == "portal@abc.example"


def test_create_requires_a_recipient_email(api_client, client_abc):
    assert api_client.post(GRANTS, headers=STAFF, json={"client_id": client_abc.id}).status_code == 422


# --- deployed-secret guard ------------------------------------------------------------


def test_api_refuses_dev_secrets_against_a_server_database_but_migrations_still_load():
    from app.core.config import Settings, insecure_secrets

    hosted = Settings(app_env="prod", database_url="postgresql+psycopg://u:p@h/db")
    assert "portal_otp_hmac_secret" in insecure_secrets(hosted)
    assert "token_encryption_secret" in insecure_secrets(hosted)
    strong = "x" * 64
    ok = Settings(
        app_env="prod", database_url="postgresql+psycopg://u:p@h/db", platform_jwt_secret=strong,
        internal_service_secret=strong, external_session_jwt_secret=strong,
        portal_otp_hmac_secret=strong, token_encryption_secret=strong,
    )
    assert insecure_secrets(ok) == []
    short = Settings(app_env="prod", database_url="postgresql+psycopg://u:p@h/db", platform_jwt_secret=strong,
                     internal_service_secret=strong, external_session_jwt_secret=strong,
                     portal_otp_hmac_secret="short", token_encryption_secret=strong)
    assert insecure_secrets(short) == ["portal_otp_hmac_secret"]
    assert insecure_secrets(Settings(app_env="development", database_url="sqlite:///x.db")) == []


def test_failed_send_does_not_block_an_immediate_retry(api_client, client_abc, mailbox):
    mailbox.outcome = MailOutcome.FAILED
    link = create_link(api_client, client_abc)
    assert redeem(api_client, link["raw_token"]).status_code == 503
    mailbox.outcome = MailOutcome.SUBMITTED
    resp = redeem(api_client, link["raw_token"])
    assert resp.status_code == 200 and resp.json()["email_sent"] is True
    assert len(mailbox.sent) == 2
