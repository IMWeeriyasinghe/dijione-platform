"""Security tests for Enhancement 1 (OTP verification) and Enhancement 2 (Copy Link).

OTP flow (corrected per C.1–C.13):
  POST /redeem  → otp_required (challenge_token UUID) for grants with contact_email
                → 403 for grants WITHOUT contact_email (C.1: no bypass)
  POST /verify-otp → validates HMAC-SHA256 code, issues session JWT with otp_verified=True

Copy Link:
  POST /grants/{public_id}/copy-link → decrypts encrypted_token, returns URL
  Legacy grants (encrypted_token=NULL) → 409
  Expired/revoked grants → 409 (C.8)
  Cache-Control: no-store on response (C.9)
"""

from __future__ import annotations

import threading
import uuid
from datetime import UTC, datetime, timedelta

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
def grant_no_email(db, client_abc):
    """Grant WITHOUT contact_email — requires administrative remediation (C.1, C.13)."""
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


def _get_challenge(db, challenge_token: str):
    """Retrieve a PortalOtpChallenge by its UUID token."""
    from sqlalchemy import select

    from app.models.portal_otp_challenge import PortalOtpChallenge

    return db.scalar(
        select(PortalOtpChallenge).where(PortalOtpChallenge.challenge_token == challenge_token)
    )


def _compute_otp_code(otp_hash: str) -> str | None:
    """Brute-force the 6-digit code from a known HMAC hash (test only).

    Iterates 000000–999999 and returns the matching code or None.
    Only feasible in tests where we control the secret.
    """
    import hashlib
    import hmac as hmac_mod

    from app.core.config import get_settings

    secret = get_settings().portal_otp_hmac_secret
    for i in range(1_000_000):
        candidate = f"{i:06d}"
        h = hmac_mod.new(secret.encode(), candidate.encode(), hashlib.sha256).hexdigest()
        if hmac_mod.compare_digest(h, otp_hash):
            return candidate
    return None


def _redeem_and_get_code(api_client, db, raw_token: str) -> tuple[str, str]:
    """Redeem a token, return (challenge_token, otp_code)."""
    resp = api_client.post("/api/talent/external/redeem", json={"token": raw_token})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "otp_required"
    challenge_token = body["challenge_token"]
    challenge = _get_challenge(db, challenge_token)
    assert challenge is not None
    code = _compute_otp_code(challenge.otp_hash)
    assert code is not None, "Could not recover OTP code from HMAC hash"
    return challenge_token, code


# --- C.1: No bypass — legacy grant without email is blocked -----------------


def test_redeem_legacy_no_email_returns_403(api_client, grant_no_email):
    """C.1: Grants without contact_email must not issue a session — 403 always."""
    resp = api_client.post(
        "/api/talent/external/redeem",
        json={"token": grant_no_email["raw_token"]},
    )
    assert resp.status_code == 403


# --- OTP: redeem returns challenge_token (UUID, C.6) -------------------------


def test_redeem_with_email_returns_challenge_token_uuid(api_client, grant_with_email):
    raw = grant_with_email["raw_token"]
    resp = api_client.post("/api/talent/external/redeem", json={"token": raw})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "otp_required"
    # challenge_token must be a UUID string (C.6)
    token = body["challenge_token"]
    assert isinstance(token, str)
    parsed = uuid.UUID(token)
    assert str(parsed) == token
    # challenge_id (sequential integer) must NOT be present
    assert "challenge_id" not in body
    # masked email must not expose full address
    assert "portal@abc.example" not in body["masked_email"]
    assert "***" in body["masked_email"]
    # email_sent field present (C.12)
    assert "email_sent" in body


# --- OTP: verify happy path using challenge_token ---------------------------


def test_verify_otp_correct_code_issues_session_with_otp_verified(api_client, db, grant_with_email):
    """C.10: Session JWT must carry otp_verified=True when issued after OTP."""
    from jose import jwt

    from app.core.config import get_settings

    challenge_token, code = _redeem_and_get_code(api_client, db, grant_with_email["raw_token"])

    verify_resp = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_token": challenge_token, "otp_code": code},
    )
    assert verify_resp.status_code == 200
    body = verify_resp.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"

    # Verify the JWT carries otp_verified=True in the external claim (C.10)
    settings = get_settings()
    claims = jwt.decode(
        body["access_token"],
        settings.external_session_jwt_secret,
        algorithms=["HS256"],
        issuer=settings.external_session_jwt_issuer,
        options={"verify_exp": False},
    )
    assert claims["external"]["otp_verified"] is True


def test_verify_otp_wrong_code_returns_401(api_client, db, grant_with_email):
    challenge_token, _ = _redeem_and_get_code(api_client, db, grant_with_email["raw_token"])
    verify_resp = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_token": challenge_token, "otp_code": "000000"},
    )
    assert verify_resp.status_code == 401


def test_verify_otp_atomic_consumption_second_use_rejected(api_client, db, grant_with_email):
    """C.5/C.6: A successfully consumed challenge token cannot be reused."""
    challenge_token, code = _redeem_and_get_code(api_client, db, grant_with_email["raw_token"])

    # First use — succeeds
    resp1 = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_token": challenge_token, "otp_code": code},
    )
    assert resp1.status_code == 200

    # Second use with same token+code — must fail
    resp2 = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_token": challenge_token, "otp_code": code},
    )
    assert resp2.status_code == 401


# --- C.5: Atomic OTP consumption / used challenge rejected ------------------


def test_verify_otp_used_challenge_rejected(api_client, db, grant_with_email):
    """C.5: A used challenge token cannot be re-submitted."""
    challenge_token, code = _redeem_and_get_code(api_client, db, grant_with_email["raw_token"])

    api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_token": challenge_token, "otp_code": code},
    )
    second = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_token": challenge_token, "otp_code": code},
    )
    assert second.status_code == 401


# --- C.5: Previous challenges invalidated on resend -------------------------


def test_resend_invalidates_previous_challenge(api_client, db, grant_with_email):
    """C.5: Resend must mark all previous challenges as used."""
    from sqlalchemy import select

    from app.models.portal_otp_challenge import PortalOtpChallenge

    raw = grant_with_email["raw_token"]

    # First redeem
    resp1 = api_client.post("/api/talent/external/redeem", json={"token": raw})
    old_token = resp1.json()["challenge_token"]
    old_challenge = _get_challenge(db, old_token)
    old_id = old_challenge.id

    # Advance time past the resend cooldown in the DB row directly
    old_challenge.last_sent_at = datetime.now(UTC) - timedelta(seconds=61)
    db.commit()

    # Second redeem (resend)
    resp2 = api_client.post("/api/talent/external/redeem", json={"token": raw})
    assert resp2.status_code == 200
    new_token = resp2.json()["challenge_token"]

    # Old challenge must now be used=True
    db.expire_all()
    old_row = db.scalar(select(PortalOtpChallenge).where(PortalOtpChallenge.id == old_id))
    assert old_row is not None
    assert old_row.used is True

    # New challenge is different UUID
    assert new_token != old_token


# --- C.4: Resend cooldown ---------------------------------------------------


def test_resend_within_cooldown_returns_429(api_client, db, grant_with_email):
    """C.4: Resending within 60 seconds must return 429."""
    raw = grant_with_email["raw_token"]

    # First redeem — succeeds and sets last_sent_at
    resp1 = api_client.post("/api/talent/external/redeem", json={"token": raw})
    assert resp1.status_code == 200

    # Immediate second redeem — within cooldown
    resp2 = api_client.post("/api/talent/external/redeem", json={"token": raw})
    assert resp2.status_code == 429


# --- C.5: Concurrent OTP verification (atomic consumption) ------------------


def test_concurrent_otp_verification_only_one_succeeds(api_client, db, grant_with_email):
    """C.5: Under concurrent submissions only one verification attempt can succeed."""
    challenge_token, code = _redeem_and_get_code(api_client, db, grant_with_email["raw_token"])

    results = []

    def try_verify():
        r = api_client.post(
            "/api/talent/external/verify-otp",
            json={"challenge_token": challenge_token, "otp_code": code},
        )
        results.append(r.status_code)

    t1 = threading.Thread(target=try_verify)
    t2 = threading.Thread(target=try_verify)
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    success = results.count(200)
    assert success == 1, f"Expected exactly 1 success, got {success}; results: {results}"


# --- C.4: Verify-OTP rate limiting ------------------------------------------


def test_verify_otp_rate_limiting_returns_429(api_client, db, grant_with_email):
    """C.4: Excessive wrong-code attempts must trigger rate-limit 429."""
    import app.api.routes.talent_external as _route_mod

    _route_mod._verify_otp_limiter.reset()
    try:
        challenge_token, _ = _redeem_and_get_code(api_client, db, grant_with_email["raw_token"])
        statuses = []
        for _ in range(15):
            r = api_client.post(
                "/api/talent/external/verify-otp",
                json={"challenge_token": challenge_token, "otp_code": "000000"},
            )
            statuses.append(r.status_code)
        assert 429 in statuses, f"Expected 429 within 15 attempts, got: {statuses}"
    finally:
        _route_mod._verify_otp_limiter.reset()


# --- C.5: Max attempts locks challenge --------------------------------------


def test_verify_otp_max_attempts_locks_challenge(api_client, db, grant_with_email):
    from sqlalchemy import select

    from app.models.portal_otp_challenge import PortalOtpChallenge

    challenge_token, _ = _redeem_and_get_code(api_client, db, grant_with_email["raw_token"])

    for _ in range(5):
        api_client.post(
            "/api/talent/external/verify-otp",
            json={"challenge_token": challenge_token, "otp_code": "000000"},
        )

    db.expire_all()
    challenge = db.scalar(
        select(PortalOtpChallenge).where(PortalOtpChallenge.challenge_token == challenge_token)
    )
    assert challenge is not None
    assert challenge.used is True


# --- C.10: Protected endpoints require otp_verified in session --------------


def test_protected_endpoint_without_otp_verified_rejected(api_client, db, grant_with_email):
    """C.10: A session minted at /redeem without OTP must be rejected on protected routes."""
    import hashlib

    from sqlalchemy import select

    from app.models.magic_link_grant import MagicLinkGrant
    from app.services.magic_link_service import MagicLinkService

    raw = grant_with_email["raw_token"]
    token_hash = hashlib.sha256(raw.encode()).hexdigest()
    grant = db.scalar(select(MagicLinkGrant).where(MagicLinkGrant.token_hash == token_hash))
    assert grant is not None

    svc = MagicLinkService(db)
    # Explicitly mint with otp_verified=False
    old_token, _ = svc.mint_session_jwt(grant, otp_verified=False)

    # Attempt to access a protected external endpoint
    resp = api_client.get(
        "/api/talent/external/dashboard",
        headers={"Authorization": f"Bearer {old_token}"},
    )
    assert resp.status_code == 401


# --- C.1 / C.13: Needs-remediation flag in grant list ----------------------


def test_grant_list_needs_remediation_flag(api_client, grant_with_email, grant_no_email):
    resp = api_client.get(
        "/api/talent/external/grants",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
    )
    assert resp.status_code == 200
    items = resp.json()
    by_pid = {g["public_id"]: g for g in items}

    # Grant with email: no remediation needed, has recoverable token
    ge = by_pid[grant_with_email["public_id"]]
    assert ge["has_recoverable_token"] is True
    assert ge["needs_remediation"] is False

    # Legacy grant without email: remediation required
    gn = by_pid[grant_no_email["public_id"]]
    assert gn["needs_remediation"] is True


# --- C.8: Copy-link on expired/revoked grant --------------------------------


def test_copy_link_expired_grant_returns_409(api_client, db, client_abc):
    """C.8: copy-link must reject expired grants."""
    from app.models.magic_link_grant import MagicLinkGrant
    from app.services.magic_link_service import encrypt_token, generate_raw_token

    raw, token_hash, token_prefix = generate_raw_token()
    grant = MagicLinkGrant(
        public_id=f"mlg-expired-{uuid.uuid4().hex[:8]}",
        client_id=client_abc.id,
        scope_type="CLIENT_WORKSPACE",
        contact_email="expired@abc.example",
        contact_name="Expired User",
        token_hash=token_hash,
        token_prefix=token_prefix,
        issued_by_user_id=900,
        issued_at=datetime.now(UTC) - timedelta(days=20),
        expires_at=datetime.now(UTC) - timedelta(days=5),  # expired
        encrypted_token=encrypt_token(raw),
    )
    db.add(grant)
    db.commit()

    resp = api_client.post(
        f"/api/talent/external/grants/{grant.public_id}/copy-link",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
    )
    assert resp.status_code == 409


def test_copy_link_revoked_grant_returns_409(api_client, db, grant_with_email):
    """C.8: copy-link must reject revoked grants."""
    # Revoke the grant
    public_id = grant_with_email["public_id"]
    revoke_resp = api_client.post(
        f"/api/talent/external/grants/{public_id}/revoke",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
    )
    assert revoke_resp.status_code == 200

    resp = api_client.post(
        f"/api/talent/external/grants/{public_id}/copy-link",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
    )
    assert resp.status_code == 409


# --- C.9: Cache-Control: no-store on copy-link response --------------------


def test_copy_link_has_no_store_cache_control(api_client, grant_with_email):
    """C.9: copy-link must set Cache-Control: no-store."""
    public_id = grant_with_email["public_id"]
    resp = api_client.post(
        f"/api/talent/external/grants/{public_id}/copy-link",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
    )
    assert resp.status_code == 200
    assert "no-store" in resp.headers.get("cache-control", "").lower()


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
    """An external portal session must not be able to call copy-link."""
    public_id = grant_with_email["public_id"]
    challenge_token, code = _redeem_and_get_code(api_client, db, grant_with_email["raw_token"])

    verify_resp = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_token": challenge_token, "otp_code": code},
    )
    external_token = verify_resp.json()["access_token"]

    resp = api_client.post(
        f"/api/talent/external/grants/{public_id}/copy-link",
        headers={"Authorization": f"Bearer {external_token}"},
    )
    assert resp.status_code in (401, 403)


# --- Grant creation: email is mandatory ------------------------------------


def test_create_grant_requires_email(api_client, client_abc):
    resp = api_client.post(
        "/api/talent/external/grants",
        headers=headers_for(900, full_name="TA Member", role="TA_MEMBER"),
        json={"client_id": client_abc.id, "contact_name": "No Email"},
    )
    assert resp.status_code == 422


# --- Cross-client isolation check ------------------------------------------


def test_otp_challenge_token_bound_to_own_grant_only(api_client, db, client_abc):
    """The challenge lookup must be grant-scoped; cross-grant token submission returns 401."""
    r1 = api_client.post(
        "/api/talent/external/grants",
        headers=headers_for(900, full_name="TA", role="TA_MEMBER"),
        json={"client_id": client_abc.id, "contact_name": "A", "contact_email": "a@abc.example"},
    )
    r2 = api_client.post(
        "/api/talent/external/grants",
        headers=headers_for(900, full_name="TA", role="TA_MEMBER"),
        json={"client_id": client_abc.id, "contact_name": "B", "contact_email": "b@abc.example"},
    )

    # Redeem both grants to get their challenge tokens
    resp1 = api_client.post("/api/talent/external/redeem", json={"token": r1.json()["raw_token"]})
    challenge_token_g1 = resp1.json()["challenge_token"]
    code_g1 = _compute_otp_code(_get_challenge(db, challenge_token_g1).otp_hash)

    resp2 = api_client.post("/api/talent/external/redeem", json={"token": r2.json()["raw_token"]})
    challenge_token_g2 = resp2.json()["challenge_token"]

    # Submitting g1's code against g2's challenge_token must fail
    result = api_client.post(
        "/api/talent/external/verify-otp",
        json={"challenge_token": challenge_token_g2, "otp_code": code_g1},
    )
    assert result.status_code == 401
