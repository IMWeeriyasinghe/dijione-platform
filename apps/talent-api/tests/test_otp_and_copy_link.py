"""Tests for Enhancement 1 (OTP verification) and Enhancement 2 (Copy Link).

OTP flow:
  POST /redeem  → returns otp_required when grant has contact_email
  POST /verify-otp → validates code, issues session JWT on success

Copy Link:
  POST /grants/{public_id}/copy-link → decrypts encrypted_token, returns URL
  Legacy grants (encrypted_token=NULL) → 409
"""

from __future__ import annotations

import pytest

from app.core.rate_limit import redeem_rate_limiter
from tests.conftest import headers_for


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
def grant_with_email(db, api_client, client_abc):
    """Active grant with contact_email — triggers OTP flow."""
    resp = api_client.post(
        "/api/talent/external/grants",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
        json={
            "client_id": client_abc.id,
            "contact_name": "Portal User",
            "contact_email": "portal@abc.example",
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture()
def grant_no_email(db, api_client, client_abc):
    """Legacy-style grant WITHOUT contact_email — bypasses OTP (direct session)."""
    import uuid
    from datetime import UTC, datetime, timedelta

    from app.models.magic_link_grant import MagicLinkGrant
    from app.services.magic_link_service import generate_raw_token

    raw, token_hash, token_prefix = generate_raw_token()
    grant = MagicLinkGrant(
        public_id=f"mlg-legacy-{uuid.uuid4().hex[:8]}",
        client_id=client_abc.id,
        scope_type="CLIENT_WORKSPACE",
        contact_email="",
        contact_name="",
        token_hash=token_hash,
        token_prefix=token_prefix,
        issued_by_user_id=900,
        issued_at=datetime.now(UTC),
        expires_at=datetime.now(UTC) + timedelta(days=14),
        encrypted_token=None,
    )
    db.add(grant)
    db.commit()
    return {"raw_token": raw, "public_id": grant.public_id}


# --- OTP: redeem returns otp_required when email is set --------------------


def test_redeem_with_email_returns_otp_required(api_client, grant_with_email):
    raw = grant_with_email["raw_token"]
    resp = api_client.post(
        "/api/talent/external/redeem",
        json={"token": raw},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "otp_required"
    assert "challenge_id" in body
    assert "masked_email" in body
    # Masked email should NOT contain the full address
    assert "portal@abc.example" not in body["masked_email"]
    assert "***" in body["masked_email"]


def test_redeem_legacy_no_email_issues_session_directly(api_client, grant_no_email):
    resp = api_client.post(
        "/api/talent/external/redeem",
        json={"token": grant_no_email["raw_token"]},
    )
    assert resp.status_code == 200
    body = resp.json()
    # Legacy path: session JWT returned directly
    assert "access_token" in body
    assert body.get("status") != "otp_required"


# --- OTP: verify-otp happy path -------------------------------------------


def test_verify_otp_with_correct_code_issues_session(api_client, db, grant_with_email):
    """Inject a known OTP code and verify it."""
    from sqlalchemy import select

    from app.models.portal_otp_challenge import PortalOtpChallenge

    # Redeem to create the challenge
    raw = grant_with_email["raw_token"]
    redeem_resp = api_client.post(
        "/api/talent/external/redeem",
        json={"token": raw},
    )
    challenge_id = redeem_resp.json()["challenge_id"]

    # Patch the OTP code directly for the test (transport is null in test env)
    stmt = select(PortalOtpChallenge).where(PortalOtpChallenge.id == challenge_id)
    challenge = db.scalar(stmt)
    assert challenge is not None
    real_code = challenge.otp_code

    verify_resp = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_id": challenge_id, "otp_code": real_code},
    )
    assert verify_resp.status_code == 200
    body = verify_resp.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"


def test_verify_otp_wrong_code_returns_401(api_client, grant_with_email):
    raw = grant_with_email["raw_token"]
    redeem_resp = api_client.post(
        "/api/talent/external/redeem",
        json={"token": raw},
    )
    challenge_id = redeem_resp.json()["challenge_id"]

    verify_resp = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_id": challenge_id, "otp_code": "000000"},
    )
    assert verify_resp.status_code == 401


def test_verify_otp_max_attempts_locks_challenge(api_client, db, grant_with_email):
    from sqlalchemy import select

    from app.models.portal_otp_challenge import PortalOtpChallenge

    raw = grant_with_email["raw_token"]
    redeem_resp = api_client.post(
        "/api/talent/external/redeem",
        json={"token": raw},
    )
    challenge_id = redeem_resp.json()["challenge_id"]

    # Exhaust 5 attempts with wrong codes
    for _ in range(5):
        api_client.post(
            "/api/talent/external/verify-otp",
            json={"challenge_id": challenge_id, "otp_code": "000000"},
        )

    stmt = select(PortalOtpChallenge).where(PortalOtpChallenge.id == challenge_id)
    challenge = db.scalar(stmt)
    db.refresh(challenge)
    assert challenge.used is True

    # Correct code now fails (challenge is locked)
    verify_resp = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_id": challenge_id, "otp_code": challenge.otp_code},
    )
    assert verify_resp.status_code == 401


def test_verify_otp_used_challenge_rejected(api_client, db, grant_with_email):
    from sqlalchemy import select

    from app.models.portal_otp_challenge import PortalOtpChallenge

    raw = grant_with_email["raw_token"]
    redeem_resp = api_client.post(
        "/api/talent/external/redeem",
        json={"token": raw},
    )
    challenge_id = redeem_resp.json()["challenge_id"]

    stmt = select(PortalOtpChallenge).where(PortalOtpChallenge.id == challenge_id)
    challenge = db.scalar(stmt)
    real_code = challenge.otp_code

    # First use — succeeds
    api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_id": challenge_id, "otp_code": real_code},
    )

    # Second use — reused challenge rejected
    second = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_id": challenge_id, "otp_code": real_code},
    )
    assert second.status_code == 401


# --- OTP: create mandate — email now required at grant creation ------------


def test_create_grant_requires_email(api_client, client_abc):
    resp = api_client.post(
        "/api/talent/external/grants",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
        json={"client_id": client_abc.id, "contact_name": "No Email"},
    )
    # contact_email is now a required field (EmailStr, no default)
    assert resp.status_code == 422


# --- Copy Link: encrypted_token present ------------------------------------


def test_copy_link_returns_access_url(api_client, grant_with_email):
    public_id = grant_with_email["public_id"]
    resp = api_client.post(
        f"/api/talent/external/grants/{public_id}/copy-link",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["public_id"] == public_id
    assert body["raw_token"]
    assert body["access_url"].endswith("#" + body["raw_token"])


def test_copy_link_url_matches_original(api_client, grant_with_email):
    """The URL returned by copy-link must equal the one-time URL from create."""
    original_url = grant_with_email["access_url"]
    public_id = grant_with_email["public_id"]
    resp = api_client.post(
        f"/api/talent/external/grants/{public_id}/copy-link",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
    )
    assert resp.json()["access_url"] == original_url


def test_copy_link_legacy_grant_returns_409(api_client, grant_no_email):
    public_id = grant_no_email["public_id"]
    resp = api_client.post(
        f"/api/talent/external/grants/{public_id}/copy-link",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
    )
    assert resp.status_code == 409


def test_copy_link_external_session_rejected(api_client, db, grant_with_email):
    """An external session (portal user) must not be able to call copy-link."""
    public_id = grant_with_email["public_id"]
    # Redeem the grant to get an external session
    raw = grant_with_email["raw_token"]
    redeem_resp = api_client.post(
        "/api/talent/external/redeem",
        json={"token": raw},
    )
    challenge_id = redeem_resp.json()["challenge_id"]

    from sqlalchemy import select

    from app.models.portal_otp_challenge import PortalOtpChallenge

    stmt = select(PortalOtpChallenge).where(PortalOtpChallenge.id == challenge_id)
    challenge = db.scalar(stmt)
    real_code = challenge.otp_code
    verify_resp = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_id": challenge_id, "otp_code": real_code},
    )
    external_token = verify_resp.json()["access_token"]

    # Try to call copy-link with the external session token
    resp = api_client.post(
        f"/api/talent/external/grants/{public_id}/copy-link",
        headers={"Authorization": f"Bearer {external_token}"},
    )
    # Must be rejected — copy-link requires a staff internal token
    assert resp.status_code in (401, 403)


# --- has_recoverable_token field in grant list ----------------------------


def test_grant_list_includes_has_recoverable_token(api_client, grant_with_email, grant_no_email):
    resp = api_client.get(
        "/api/talent/external/grants",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
    )
    assert resp.status_code == 200
    items = resp.json()
    by_pid = {g["public_id"]: g for g in items}

    assert by_pid[grant_with_email["public_id"]]["has_recoverable_token"] is True
    assert by_pid[grant_no_email["public_id"]]["has_recoverable_token"] is False
