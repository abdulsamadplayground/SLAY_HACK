"""S0: the app skeleton imports and the health endpoint answers (no LLM, no model)."""

from __future__ import annotations

import json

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


def test_health_reports_llm_status_and_never_leaks_key() -> None:
    client = TestClient(app)
    body = client.get("/api/health").json()
    # LLM status fields are always present for the UI to read.
    assert "llm_enabled" in body
    assert isinstance(body["llm_enabled"], bool)
    assert "llm_model" in body  # model id when enabled, else null
    # The key is never exposed under any plausible field name.
    blob = json.dumps(body).lower()
    for leaked in ("api_key", "apikey", "authorization", "bearer", "sk-"):
        assert leaked not in blob


def test_health_llm_disabled_when_no_key(monkeypatch) -> None:
    for name in ("LLM_API_KEY", "FIXFIRST_LLM_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    body = TestClient(app).get("/api/health").json()
    assert body["llm_enabled"] is False
    assert body["llm_model"] is None


def test_health_llm_enabled_reports_model_not_key(monkeypatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "sk-not-a-real-key")
    monkeypatch.setenv("LLM_MODEL", "some-model")
    body = TestClient(app).get("/api/health").json()
    assert body["llm_enabled"] is True
    assert body["llm_model"] == "some-model"
    assert "sk-not-a-real-key" not in json.dumps(body)
