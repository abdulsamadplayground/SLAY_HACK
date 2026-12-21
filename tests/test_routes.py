"""S5 + S8 API route tests via the FastAPI TestClient (template mode, no network)."""

from __future__ import annotations

import struct

from fastapi.testclient import TestClient
from fixfirst.main import app

client = TestClient(app)


def _tiny_jpeg() -> bytes:
    exif = b"Exif\x00\x00GPS_SECRET"
    app1 = b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif
    return b"\xff\xd8" + app1 + b"\xff\xd9"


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


# --- multipart upload intake (S8) --------------------------------------------
def test_multipart_upload_accepted_and_reports() -> None:
    resp = client.post(
        "/api/cases",
        data={"category": "vacuum_cleaner", "text": "it lost suction"},
        files={"images": ("photo.jpg", _tiny_jpeg(), "image/jpeg")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["verdict"] in {"SAFE_TO_TRY", "CHECK_FIRST", "DO_NOT_DIY"}
    assert body["mode"] in {"template", "llm"}
    assert body["evidence"] is not None  # evidence block populated from upload


def test_multipart_rejects_unsupported_file_type() -> None:
    resp = client.post(
        "/api/cases",
        data={"category": "vacuum_cleaner", "text": "x"},
        files={"doc": ("notes.txt", b"hello", "text/plain")},
    )
    assert resp.status_code == 415


def test_multipart_rejects_too_many_images() -> None:
    jpg = _tiny_jpeg()
    files = [("images", (f"p{i}.jpg", jpg, "image/jpeg")) for i in range(4)]
    resp = client.post(
        "/api/cases",
        data={"category": "vacuum_cleaner", "text": "x"},
        files=files,
    )
    assert resp.status_code == 400


def test_multipart_requires_category() -> None:
    resp = client.post(
        "/api/cases",
        data={"text": "no category here"},
        files={"images": ("p.jpg", _tiny_jpeg(), "image/jpeg")},
    )
    assert resp.status_code == 400
