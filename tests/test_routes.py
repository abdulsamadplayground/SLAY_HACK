"""S5 API route tests via the FastAPI TestClient (template mode, no network)."""

from __future__ import annotations

from fastapi.testclient import TestClient
from fixfirst.main import app

client = TestClient(app)


def test_create_case_returns_valid_report() -> None:
    resp = client.post("/api/cases", json={"category": "vacuum_cleaner", "text": "it lost suction"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"] == "SAFE_TO_TRY"
    assert body["mode"] == "template"
    assert body["safe_steps"]


def test_create_case_hard_stop_has_no_steps() -> None:
    resp = client.post(
        "/api/cases",
        json={"category": "small_kitchen_appliance", "text": "water got inside the base"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"] == "DO_NOT_DIY"
    assert body["safe_steps"] == []
    assert body["escalation"]


def test_demo_list_and_run() -> None:
    listing = client.get("/api/demo")
    assert listing.status_code == 200
    ids = listing.json()["cases"]
    assert len(ids) >= 5
    report = client.get(f"/api/demo/{ids[0]}")
    assert report.status_code == 200
    assert report.json()["mode"] == "demo"


def test_demo_unknown_is_404() -> None:
    assert client.get("/api/demo/not-a-case").status_code == 404
