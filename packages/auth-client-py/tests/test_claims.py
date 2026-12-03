from datetime import UTC, datetime, timedelta

import pytest
from jose import jwt

from auth_client_py.claims import InvalidTokenError, decode_claims

SECRET = "test-secret"


def _issue(**claims) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": "42",
        "iat": now,
        "exp": now + timedelta(minutes=60),
        "iss": "dijione-dev-identity",
        **claims,
    }
    return jwt.encode(payload, SECRET, algorithm="HS256")


def test_decode_claims_round_trip():
    token = _issue(
        is_active=True,
        platform_role="PLATFORM_USER",
        platform_permissions=[],
        module_roles={
            "talent-flow": {
                "role": "TA_MEMBER",
                "client_id": None,
                "client_ids": [1, 2],
                "permissions": ["talent.requests.read", "talent.requests.update"],
            }
        },
    )
    claims = decode_claims(token, secret=SECRET)
    assert claims.user_id == 42
    assert claims.is_active is True
    talent = claims.module("talent-flow")
    assert talent is not None
    assert talent.role == "TA_MEMBER"
    assert talent.client_ids == [1, 2]
    assert talent.has("talent.requests.read")
    assert not talent.has("talent.requests.review")
    assert claims.module("birthday") is None


def test_decode_claims_parses_external_claim_when_present():
    token = _issue(
        is_active=True,
        platform_role="PLATFORM_USER",
        platform_permissions=[],
        module_roles={
            "talent-flow": {
                "role": "TALENT_CLIENT",
                "client_id": None,
                "client_ids": None,
                "client_public_id": "cli-cms-group",
                "client_public_ids": ["cli-cms-group"],
                "permissions": ["talent.dashboard.read_own", "talent.requests.read_own"],
            }
        },
        external={"grant_id": 7},
    )
    claims = decode_claims(token, secret=SECRET)
    assert claims.supplier is None
    assert claims.external is not None
    assert claims.external.grant_id == 7
    assert claims.external.otp_verified is False


def test_decode_claims_reads_otp_verified_only_when_true_in_the_external_claim():
    base = dict(is_active=True, platform_role="PLATFORM_USER", platform_permissions=[], module_roles={})
    verified = decode_claims(_issue(**base, external={"grant_id": 7, "otp_verified": True}), secret=SECRET)
    assert verified.external.otp_verified is True
    top_level = decode_claims(_issue(**base, external={"grant_id": 7}, otp_verified=True), secret=SECRET)
    assert top_level.external.otp_verified is False


def test_decode_claims_external_defaults_to_none_when_absent():
    token = _issue(
        is_active=True, platform_role="PLATFORM_USER", platform_permissions=[], module_roles={}
    )
    claims = decode_claims(token, secret=SECRET)
    assert claims.external is None


def test_decode_claims_rejects_bad_signature():
    token = jwt.encode(
        {"sub": "1", "iss": "dijione-dev-identity"}, "wrong-secret", algorithm="HS256"
    )
    with pytest.raises(InvalidTokenError):
        decode_claims(token, secret=SECRET)


def test_decode_claims_rejects_expired_token():
    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": "1", "iss": "dijione-dev-identity", "exp": now - timedelta(minutes=1)},
        SECRET,
        algorithm="HS256",
    )
    with pytest.raises(InvalidTokenError):
        decode_claims(token, secret=SECRET)


def test_decode_claims_rejects_wrong_issuer():
    token = jwt.encode({"sub": "1", "iss": "someone-else"}, SECRET, algorithm="HS256")
    with pytest.raises(InvalidTokenError):
        decode_claims(token, secret=SECRET)
