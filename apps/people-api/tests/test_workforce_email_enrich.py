"""Email lookups ignore case and spaces, and never guess between two records."""

import os

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.workforce import WorkforceDirectoryEntry

URL = "/api/people/workforce-directory/email-enrich"


def entry(bamboohr_id: str, email: str | None, department: str, status: str = "Active", present: bool = True):
    return WorkforceDirectoryEntry(
        bamboohr_id=bamboohr_id,
        display_name=f"Person {bamboohr_id}",
        work_email=email,
        department=department,
        job_title="",
        location="",
        employment_status=status,
        present_in_source=present,
    )


def enrich(emails: list[str], token: str | None = None):
    headers = {"X-Internal-Token": token or os.environ["INTERNAL_SERVICE_SECRET"]}
    return TestClient(app).post(URL, json={"emails": emails}, headers=headers)


def test_matching_ignores_case_and_spaces_on_both_sides(db):
    db.add(entry("1", " Jane.Doe@Example.com ", "Client A"))
    db.commit()
    response = enrich(["  JANE.doe@example.COM"])
    assert response.status_code == 200
    assert response.json() == [
        {"work_email": "jane.doe@example.com", "department": "Client A", "employment_status": "Active"}
    ]


@pytest.mark.parametrize(("status", "present"), [("Active", True), ("Inactive", True), ("Active", False)])
def test_a_shared_email_is_never_resolved(db, status, present):
    db.add_all(
        [
            entry("1", "shared@example.com", "Client A"),
            entry("2", "Shared@Example.com", "Client B", status, present),
            entry("3", "unique@example.com", "Client C"),
        ]
    )
    db.commit()
    rows = enrich(["shared@example.com", "unique@example.com"]).json()
    assert [(r["work_email"], r["department"]) for r in rows] == [("unique@example.com", "Client C")]


def test_blank_and_unknown_emails_match_nothing(db):
    db.add_all([entry("1", "", "Client A"), entry("2", None, "Client B")])
    db.commit()
    assert enrich(["", "  ", "nobody@example.com"]).json() == []


def test_the_internal_token_is_required(db):
    assert enrich(["jane@example.com"], token="wrong").status_code == 401
    wrong_header = {"X-Internal-Service-Secret": os.environ["INTERNAL_SERVICE_SECRET"]}
    assert TestClient(app).post(URL, json={"emails": []}, headers=wrong_header).status_code == 401
