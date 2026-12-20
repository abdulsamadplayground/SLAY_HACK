"""S0: the app skeleton imports and the health endpoint answers (no LLM, no model)."""

from __future__ import annotations

from fastapi.testclient import TestClient
from fixfirst.main import app


def test_health_ok() -> None:
    client = TestClient(app)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["service"] == "fixfirst-api"
    assert "version" in body
