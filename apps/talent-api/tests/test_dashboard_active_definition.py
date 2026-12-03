"""Active requests / applications / offers on the staff dashboard count only
work on an APPROVED/IN_PROGRESS request whose Lever posting is still open."""

from __future__ import annotations

from app.models.application import Application
from app.models.candidate import Candidate
from app.models.client import Client
from app.models.recruitment_posting_ref import RecruitmentPostingRef
from app.models.talent_request import TalentRequest
from tests.conftest import headers_for

TA = headers_for(901, full_name="TA", role="TA_MEMBER")


def _request(db, client, code, lifecycle, posting=None):
    r = TalentRequest(
        request_code=code, client_id=client.id, designation=code, description="", required_skills="",
        seniority="", location="", engagement_type="", notes="", created_by=1,
        lifecycle_status=lifecycle, posting_external_id=posting,
    )
    db.add(r)
    db.flush()
    return r


def _app(db, request, status, stage="SCREENING"):
    c = Candidate(full_name=f"{request.request_code}-{status}", email="", phone="", professional_title="",
                  summary="", location="", skills="", cv_reference="", source="LEVER")
    db.add(c)
    db.flush()
    db.add(Application(candidate_id=c.id, talent_request_id=request.id, status=status, current_stage=stage))


def test_active_counts_exclude_closed_postings_pending_requests_and_closed_applications(api_client, db):
    client = Client(name="ABC", status="ACTIVE", platform_client_id="cli-abc-dash")
    db.add(client)
    db.flush()
    for ext, state, archived in (("p-open", "published", False), ("p-closed", "closed", False),
                                 ("p-archived", "internal", True)):
        db.add(RecruitmentPostingRef(external_id=ext, title=ext, state=state, archived=archived))
    open_req = _request(db, client, "OPEN", "IN_PROGRESS", "p-open")
    manual_req = _request(db, client, "MANUAL", "APPROVED")
    closed_req = _request(db, client, "CLOSED", "IN_PROGRESS", "p-closed")
    archived_req = _request(db, client, "ARCH", "IN_PROGRESS", "p-archived")
    pending_req = _request(db, client, "PEND", "PENDING_REVIEW", "p-open-2")
    for status in ("ACTIVE", "SHORTLISTED", "REJECTED", "HIRED", "WITHDRAWN"):
        _app(db, open_req, status)
    _app(db, open_req, "ACTIVE", stage="OFFER")
    _app(db, manual_req, "CLIENT_REVIEW")
    for r in (closed_req, archived_req, pending_req):
        _app(db, r, "ACTIVE")
        _app(db, r, "OFFER", stage="OFFER")
    db.commit()

    body = api_client.get("/api/talent/ta/dashboard", headers=TA).json()
    assert body["active_requests"] == 2
    # OPEN: ACTIVE, SHORTLISTED, ACTIVE@OFFER · MANUAL: CLIENT_REVIEW
    assert body["active_applications"] == 4
    assert body["offers_in_progress"] == 1
