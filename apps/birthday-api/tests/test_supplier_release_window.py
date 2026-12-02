"""Supplier Release Window (supplier_release_window_days): gate, auto-release, and cross-field validation.

Covers:
- PREPARED_EARLY flag assigned when birthday > release_window days away on verify
- Auto-release clears PREPARED_EARLY once birthday enters the window
- Cross-field: Preparation Window must be >= Release Window
- Settings read/write round-trip via API
- Daily scan processes PREPARED_EARLY auto-release
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from tests.conftest import headers_for


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _seed_supplier(db):
    from app.models.supplier import Supplier

    s = Supplier(name="Release Bakes", lead_time_days=3, primary_contact_email="rb@supplier.example.com")
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


def _create_order(api_client, headers, days_away: int, employee_id: str = "srw-emp-1"):
    payload = {
        "employee_id": employee_id,
        "employee_number": employee_id,
        "employee_name": "Release Window Test",
        "employee_email": f"{employee_id}@example.com",
        "birthday_date": str(date.today() + timedelta(days=days_away)),
        "office_location": "Colombo",
    }
    return api_client.post("/api/birthday/orders", json=payload, headers=headers).json()


def _set_config(api_client, headers, **fields):
    r = api_client.patch("/api/birthday/config", json=fields, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def _assign_supplier_and_verify(api_client, headers, order_id, supplier_id, days_away):
    from app.models.birthday_order import BirthdayOrder
    # assign supplier via PATCH
    api_client.patch(
        f"/api/birthday/orders/{order_id}",
        json={
            "supplier_id": supplier_id,
            "delivery_date": str(date.today() + timedelta(days=max(1, days_away - 2))),
        },
        headers=headers,
    )
    return api_client.post(f"/api/birthday/orders/{order_id}/verify", json={}, headers=headers)


# ---------------------------------------------------------------------------
# PREPARED_EARLY gate: verify while outside release window → REQUIRES_REVIEW
# ---------------------------------------------------------------------------

class TestPreparedEarlyGate:
    def test_verify_outside_window_routes_to_requires_review_prepared_early(self, api_client, db):
        supplier = _seed_supplier(db)
        headers = headers_for(5001, role="BIRTHDAY_ADMIN")
        # Set release window to 14 days; create order 30 days away → outside window
        _set_config(api_client, headers, supplier_release_window_days=14)

        order = _create_order(api_client, headers, days_away=30, employee_id="srw-pe-1")
        resp = _assign_supplier_and_verify(api_client, headers, order["id"], supplier.id, days_away=30)
        assert resp.status_code == 200
        body = resp.json()
        assert body["auto_released"] is False
        assert body["order"]["status"] == "REQUIRES_REVIEW"
        assert body["order"]["exception_reason"] == "PREPARED_EARLY"

    def test_verify_inside_window_auto_releases_normally(self, api_client, db):
        supplier = _seed_supplier(db)
        headers = headers_for(5002, role="BIRTHDAY_ADMIN")
        _set_config(api_client, headers, supplier_release_window_days=14)

        order = _create_order(api_client, headers, days_away=10, employee_id="srw-pe-2")
        resp = _assign_supplier_and_verify(api_client, headers, order["id"], supplier.id, days_away=10)
        assert resp.status_code == 200
        body = resp.json()
        assert body["auto_released"] is True
        assert body["order"]["status"] == "SENT_TO_SUPPLIER"
        assert body["order"]["exception_reason"] is None

    def test_verify_exactly_at_window_boundary_auto_releases(self, api_client, db):
        """birthday_date == today + release_window days should still auto-release (inclusive <=)."""
        supplier = _seed_supplier(db)
        headers = headers_for(5003, role="BIRTHDAY_ADMIN")
        _set_config(api_client, headers, supplier_release_window_days=14)

        order = _create_order(api_client, headers, days_away=14, employee_id="srw-pe-3")
        resp = _assign_supplier_and_verify(api_client, headers, order["id"], supplier.id, days_away=14)
        body = resp.json()
        assert body["auto_released"] is True
        assert body["order"]["status"] == "SENT_TO_SUPPLIER"


# ---------------------------------------------------------------------------
# Auto-release via daily scan when PREPARED_EARLY enters the window
# ---------------------------------------------------------------------------

class TestPreparedEarlyAutoRelease:
    def test_daily_scan_releases_prepared_early_once_in_window(self, api_client, db):
        from datetime import UTC, datetime
        from app.models.birthday_order import BirthdayOrder
        from app.models.detection_config import BirthdayDetectionConfig

        supplier = _seed_supplier(db)
        headers = headers_for(5010, role="BIRTHDAY_ADMIN")
        _set_config(api_client, headers, supplier_release_window_days=14, window_lookahead_days=45)

        # Create and manually set an order to REQUIRES_REVIEW/PREPARED_EARLY with birthday today+10
        order = _create_order(api_client, headers, days_away=10, employee_id="srw-ar-1")
        oid = order["id"]

        db_order = db.get(BirthdayOrder, oid)
        db_order.supplier_id = supplier.id
        db_order.delivery_date = date.today() + timedelta(days=8)
        db_order.address_verification_status = "VERIFIED"
        db_order.status = "REQUIRES_REVIEW"
        db_order.exception_reason = "PREPARED_EARLY"
        db.commit()

        # Run the daily scan — should auto-release this order (10 <= 14)
        resp = api_client.post("/api/birthday/admin/run-detection", headers=headers)
        assert resp.status_code == 200
        summary = resp.json()
        assert summary["prepared_early_released"] >= 1

        db.refresh(db_order)
        assert db_order.status == "SENT_TO_SUPPLIER"
        assert db_order.exception_reason is None

    def test_daily_scan_does_not_release_prepared_early_still_outside_window(self, api_client, db):
        from app.models.birthday_order import BirthdayOrder

        supplier = _seed_supplier(db)
        headers = headers_for(5011, role="BIRTHDAY_ADMIN")
        _set_config(api_client, headers, supplier_release_window_days=14, window_lookahead_days=45)

        order = _create_order(api_client, headers, days_away=25, employee_id="srw-ar-2")
        oid = order["id"]

        db_order = db.get(BirthdayOrder, oid)
        db_order.supplier_id = supplier.id
        db_order.delivery_date = date.today() + timedelta(days=22)
        db_order.address_verification_status = "VERIFIED"
        db_order.status = "REQUIRES_REVIEW"
        db_order.exception_reason = "PREPARED_EARLY"
        db.commit()

        api_client.post("/api/birthday/admin/run-detection", headers=headers)

        db.refresh(db_order)
        # 25 days > 14 day window → should stay in REQUIRES_REVIEW
        assert db_order.status == "REQUIRES_REVIEW"
        assert db_order.exception_reason == "PREPARED_EARLY"


# ---------------------------------------------------------------------------
# Cross-field validation: Preparation >= Release
# ---------------------------------------------------------------------------

class TestCrossFieldValidation:
    def test_patch_rejects_preparation_less_than_release(self, api_client, db):
        headers = headers_for(5020, role="BIRTHDAY_ADMIN")
        # preparation=10 < release=20 → 422
        resp = api_client.patch(
            "/api/birthday/config",
            json={"window_lookahead_days": 10, "supplier_release_window_days": 20},
            headers=headers,
        )
        assert resp.status_code == 422
        detail = resp.json()["detail"]
        assert "Preparation" in str(detail) or "preparation" in str(detail).lower() or "release" in str(detail).lower()

    def test_patch_accepts_preparation_equal_to_release(self, api_client, db):
        headers = headers_for(5021, role="BIRTHDAY_ADMIN")
        resp = api_client.patch(
            "/api/birthday/config",
            json={"window_lookahead_days": 14, "supplier_release_window_days": 14},
            headers=headers,
        )
        assert resp.status_code == 200

    def test_patch_accepts_preparation_greater_than_release(self, api_client, db):
        headers = headers_for(5022, role="BIRTHDAY_ADMIN")
        resp = api_client.patch(
            "/api/birthday/config",
            json={"window_lookahead_days": 45, "supplier_release_window_days": 14},
            headers=headers,
        )
        assert resp.status_code == 200

    def test_patch_independent_field_bypass_cross_check(self, api_client, db):
        """Updating only one field when both are within range must not trigger the cross-check."""
        headers = headers_for(5023, role="BIRTHDAY_ADMIN")
        # First set a valid baseline
        api_client.patch(
            "/api/birthday/config",
            json={"window_lookahead_days": 45, "supplier_release_window_days": 14},
            headers=headers,
        )
        # Update only release window; server already has preparation=45 → 45 >= 20 OK
        resp = api_client.patch(
            "/api/birthday/config",
            json={"supplier_release_window_days": 20},
            headers=headers,
        )
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Settings read/write
# ---------------------------------------------------------------------------

class TestConfigRoundTrip:
    def test_config_includes_supplier_release_window_days(self, api_client, db):
        headers = headers_for(5030, role="BIRTHDAY_ADMIN")
        cfg = api_client.get("/api/birthday/config", headers=headers).json()
        assert "supplier_release_window_days" in cfg
        assert isinstance(cfg["supplier_release_window_days"], int)

    def test_patch_updates_supplier_release_window_days(self, api_client, db):
        headers = headers_for(5031, role="BIRTHDAY_ADMIN")
        resp = api_client.patch(
            "/api/birthday/config",
            json={"supplier_release_window_days": 7},
            headers=headers,
        )
        assert resp.status_code == 200
        assert resp.json()["supplier_release_window_days"] == 7

    def test_supplier_release_window_range_validation(self, api_client, db):
        headers = headers_for(5032, role="BIRTHDAY_ADMIN")
        # Too small
        assert api_client.patch(
            "/api/birthday/config", json={"supplier_release_window_days": 0}, headers=headers,
        ).status_code == 422
        # Too large
        assert api_client.patch(
            "/api/birthday/config", json={"supplier_release_window_days": 61}, headers=headers,
        ).status_code == 422
        # Boundaries are valid
        assert api_client.patch(
            "/api/birthday/config", json={"supplier_release_window_days": 1}, headers=headers,
        ).status_code == 200
        assert api_client.patch(
            "/api/birthday/config", json={"supplier_release_window_days": 60}, headers=headers,
        ).status_code == 200
