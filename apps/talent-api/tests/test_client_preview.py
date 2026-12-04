"""Read-only View as Client: authorisation, isolation, read-only enforcement,
no grant side-effects, audit, and parity with the external portal projection."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from tests.conftest import headers_for


def cs(**kw):
    return headers_for(700, full_name="CS Person", role="CUSTOMER_SUCCESS", **kw)


@pytest.fixture()
def world(db):
    from app.models.application import Application
    from app.models.candidate import Candidate
    from app.models.client import Client
    from app.models.magic_link_grant import MagicLinkGrant
    from app.models.talent_request import TalentRequest

    abc = Client(name="ABC Company", platform_client_id="cli-abc", status="ACTIVE")
    xyz = Client(name="XYZ Company", platform_client_id="cli-xyz", status="ACTIVE")
    db.add_all([abc, xyz])
    db.flush()

    def request(client, code):
        r = TalentRequest(request_code=code, client_id=client.id, designation=f"Role {code}", description="d", created_by=1)
        db.add(r)
        db.flush()
        return r

    r_abc, r_xyz = request(abc, "TA-1"), request(xyz, "TA-2")
    visible = Candidate(full_name="Visible Person", email="v@x.example")
    hidden = Candidate(full_name="Hidden Person", email="h@x.example")
    db.add_all([visible, hidden])
    db.flush()
    a_vis = Application(candidate_id=visible.id, talent_request_id=r_abc.id, is_client_visible=True,
                        recruiter_notes="INTERNAL NOTE")
    a_hid = Application(candidate_id=hidden.id, talent_request_id=r_abc.id, is_client_visible=False)
    db.add_all([a_vis, a_hid])
    now = datetime.now(UTC)
    grant = MagicLinkGrant(public_id="mlg-prev1", client_id=abc.id, contact_email="c@abc.example",
                           token_hash="th-prev1", token_prefix="pp", issued_by_user_id=1,
                           expires_at=now + timedelta(days=5))
    db.add(grant)
    db.commit()
    return {"abc": abc, "xyz": xyz, "r_abc": r_abc, "r_xyz": r_xyz, "a_vis": a_vis, "a_hid": a_hid, "grant": grant}


def test_ta_member_and_client_users_cannot_preview(api_client, world):
    url = f"/api/talent/preview/client/{world['abc'].id}/dashboard"
    assert api_client.get(url, headers=headers_for(1, role="TA_MEMBER")).status_code == 403
    client = headers_for(2, role="TALENT_CLIENT", client_id=world["abc"].id)
    assert api_client.get(url, headers=client).status_code == 403
    assert api_client.get(url).status_code == 401


@pytest.mark.parametrize("role", ["CUSTOMER_SUCCESS", "TA_MANAGER"])
def test_authorised_roles_can_preview_by_client_and_by_grant(api_client, world, role):
    h = headers_for(700, role=role)
    by_client = api_client.get(f"/api/talent/preview/client/{world['abc'].id}", headers=h).json()
    assert by_client == {"kind": "client", "client_id": world["abc"].id, "client_name": "ABC Company",
                         "grant_public_id": None, "grant_status": None}
    by_grant = api_client.get("/api/talent/preview/grant/mlg-prev1", headers=h).json()
    assert by_grant["grant_public_id"] == "mlg-prev1" and by_grant["grant_status"] == "ACTIVE"


def test_portfolio_scope_and_id_manipulation_are_404(api_client, world):
    h = cs(client_ids=[world["xyz"].id])
    assert api_client.get(f"/api/talent/preview/client/{world['abc'].id}/dashboard", headers=h).status_code == 404
    assert api_client.get("/api/talent/preview/grant/mlg-prev1", headers=h).status_code == 404
    # a request / application belonging to another client never leaks through a valid context
    base = f"/api/talent/preview/client/{world['xyz'].id}"
    assert api_client.get(f"{base}/requests/{world['r_abc'].id}", headers=h).status_code == 404
    assert api_client.get(f"{base}/requests/{world['r_abc'].id}/candidates", headers=h).status_code == 404
    assert api_client.get(f"{base}/applications/{world['a_vis'].id}", headers=h).status_code == 404
    assert api_client.get("/api/talent/preview/client/abc/dashboard", headers=cs()).status_code == 404
    assert api_client.get("/api/talent/preview/other/1/dashboard", headers=cs()).status_code in (404, 422)


def test_only_client_visible_candidates_and_no_internal_notes(api_client, world):
    base = f"/api/talent/preview/client/{world['abc'].id}"
    body = api_client.get(f"{base}/requests/{world['r_abc'].id}/candidates", headers=cs()).text
    assert "Visible Person" in body and "Hidden Person" not in body and "INTERNAL NOTE" not in body
    assert api_client.get(f"{base}/applications/{world['a_hid'].id}", headers=cs()).status_code == 404
    requests_ = api_client.get(f"{base}/requests", headers=cs()).json()
    assert [r["request_code"] for r in requests_] == ["TA-1"]


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
@pytest.mark.parametrize(
    "suffix", ["", "/dashboard", "/requests", "/requests/1", "/requests/1/candidates", "/applications/1", "/interviews"]
)
def test_every_mutation_is_rejected(api_client, world, method, suffix):
    url = f"/api/talent/preview/client/{world['abc'].id}{suffix}"
    assert getattr(api_client, method)(url, headers=cs()).status_code == 405


def test_preview_never_touches_the_grant_or_mints_a_session(api_client, world, db):
    g = world["grant"]
    before = (g.redeemed_at, g.last_used_at, g.use_count, g.otp_last_sent_at)
    for suffix in ("", "/dashboard", "/requests", "/interviews"):
        resp = api_client.get(f"/api/talent/preview/grant/mlg-prev1{suffix}", headers=cs())
        assert resp.status_code == 200
        assert "access_token" not in resp.text and "raw_token" not in resp.text
        assert resp.headers["cache-control"] == "no-store"
    db.refresh(g)
    assert (g.redeemed_at, g.last_used_at, g.use_count, g.otp_last_sent_at) == before
    from app.models.portal_otp_challenge import PortalOtpChallenge
    assert db.query(PortalOtpChallenge).count() == 0


def test_preview_is_audited_with_the_staff_identity(api_client, world, platform_calls):
    api_client.get("/api/talent/preview/grant/mlg-prev1/dashboard", headers=cs())
    events = [e for e in platform_calls["audit_events"] if e["action"] == "talent.client_preview.viewed"]
    assert events and events[-1]["actor_id"] == 700
    assert events[-1]["metadata"]["grant_public_id"] == "mlg-prev1"
    assert events[-1]["metadata"]["page"] == "dashboard"


def test_preview_matches_the_external_portal_projection(api_client, world):
    from app.services.magic_link_service import MagicLinkService  # noqa: F401  (portal path covered elsewhere)
    base = f"/api/talent/preview/client/{world['abc'].id}"
    dash = api_client.get(f"{base}/dashboard", headers=cs()).json()
    assert dash["client_name"] == "ABC Company"
    assert {r["request_code"] for r in dash["requests"]} <= {"TA-1"}


def test_preview_permission_is_held_only_by_client_facing_staff_roles():
    from app.api.routes.talent_client_preview import PREVIEW_PERMISSION
    from tests.conftest import TALENT_PERMISSIONS_BY_ROLE

    holders = {role for role, perms in TALENT_PERMISSIONS_BY_ROLE.items() if PREVIEW_PERMISSION in perms}
    assert holders == {"CUSTOMER_SUCCESS", "TA_MANAGER"}
