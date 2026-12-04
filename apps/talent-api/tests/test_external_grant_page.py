"""Server-side search / filter / sort / pagination for Client Access Links
(GET /api/talent/external/grants/page)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from tests.conftest import headers_for

URL = "/api/talent/external/grants/page"


def _staff():
    return headers_for(900, full_name="TA Member", role="TA_MEMBER")


@pytest.fixture()
def seeded(db):
    from app.models.client import Client
    from app.models.magic_link_grant import MagicLinkGrant

    abc = Client(name="ABC Company", platform_client_id="cli-abc", status="ACTIVE")
    xyz = Client(name="XYZ Company", platform_client_id="cli-xyz", status="ACTIVE")
    db.add_all([abc, xyz])
    db.commit()
    now = datetime.now(UTC)
    grants = []
    for i in range(23):
        client = abc if i % 2 == 0 else xyz
        g = MagicLinkGrant(
            public_id=f"mlg-{i:04d}",
            client_id=client.id,
            contact_name=f"Contact {i:02d}",
            contact_email=f"person{i}@example.com",
            token_hash=f"hash-{i}",
            token_prefix=f"pfx{i}",
            issued_by_user_id=900,
            issued_at=now - timedelta(hours=i),
            expires_at=now + timedelta(days=i + 1),
            use_count=i,
        )
        grants.append(g)
    grants[0].revoked_at = now
    grants[1].expires_at = now - timedelta(days=1)
    grants[2].redeemed_at = now
    db.add_all(grants)
    db.commit()
    return {"abc": abc, "xyz": xyz}


def test_default_page_is_ten_newest_first_with_counts(api_client, seeded):
    body = api_client.get(URL, headers=_staff()).json()
    assert body["page_size"] == 10 and body["total"] == 23 and body["total_pages"] == 3
    assert len(body["items"]) == 10
    assert body["items"][0]["public_id"] == "mlg-0000"
    page3 = api_client.get(URL, params={"page": 3}, headers=_staff()).json()
    assert len(page3["items"]) == 3


def test_pages_never_overlap(api_client, seeded):
    seen = []
    for p in (1, 2, 3):
        seen += [i["public_id"] for i in api_client.get(URL, params={"page": p}, headers=_staff()).json()["items"]]
    assert len(seen) == len(set(seen)) == 23


def test_search_covers_client_contact_email_and_reference(api_client, seeded):
    def ids(q):
        return {i["public_id"] for i in api_client.get(URL, params={"q": q, "page_size": 100}, headers=_staff()).json()["items"]}

    assert len(ids("xyz company")) == 11
    assert ids("Contact 07") == {"mlg-0007"}
    assert ids("person12@") == {"mlg-0012"}
    assert ids("mlg-0019") == {"mlg-0019"}
    # token material is never searchable
    assert ids("hash-3") == set() and ids("pfx3") == set()


def test_status_redeemed_and_expiring_filters(api_client, seeded):
    def total(**params):
        return api_client.get(URL, params=params, headers=_staff()).json()["total"]

    assert total(status="REVOKED") == 1
    assert total(status="EXPIRED") == 1
    assert total(status="ACTIVE") == 21
    assert total(redeemed="true") == 1
    assert total(redeemed="false") == 22
    # expires in 1..7 days, active only (grant 0 revoked, grant 1 expired)
    assert total(expiring_within_days=7) == 5
    assert total(client_id=seeded["abc"].id) == 12


def test_sort_by_uses_ascending(api_client, seeded):
    items = api_client.get(URL, params={"sort": "use_count", "direction": "asc"}, headers=_staff()).json()["items"]
    assert [i["use_count"] for i in items] == list(range(10))


def test_invalid_page_size_and_sort_rejected(api_client, seeded):
    assert api_client.get(URL, params={"page_size": 7}, headers=_staff()).status_code == 422
    assert api_client.get(URL, params={"sort": "token_hash"}, headers=_staff()).status_code == 422


def test_portfolio_staff_only_see_their_clients(api_client, seeded):
    h = headers_for(901, full_name="P", role="TA_MEMBER", client_ids=[seeded["abc"].id])
    body = api_client.get(URL, params={"page_size": 100}, headers=h).json()
    assert body["total"] == 12
    assert {i["client_name"] for i in body["items"]} == {"ABC Company"}
    # manipulated client id outside scope -> empty
    assert api_client.get(URL, params={"client_id": seeded["xyz"].id}, headers=h).json()["total"] == 0
    # search cannot reach out of scope
    assert api_client.get(URL, params={"q": "XYZ"}, headers=h).json()["total"] == 0


def test_response_never_contains_token_material(api_client, seeded):
    body = api_client.get(URL, params={"page_size": 100}, headers=_staff()).text
    assert "hash-" not in body and "raw_token" not in body and "access_url" not in body


def test_client_user_cannot_list(api_client, seeded):
    h = headers_for(5, full_name="Client", role="TALENT_CLIENT", client_ids=[seeded["abc"].id])
    assert api_client.get(URL, headers=h).status_code in (401, 403)
