"""Regression tests for the ml media-extractor seam (svc <-> ml).

``ml.vision.extract_photo`` takes a SEQUENCE of paths. A bare string path would
be iterated character-by-character, so every "path" (one char) is unreadable and
the extractor wrongly reports ``image_unreadable`` while never analysing the real
image. These tests pin the adapter to the real ml contract so an uploaded,
readable image is actually analysed.
"""

from __future__ import annotations

import io

from fixfirst import media_adapter
from fixfirst.uploads import IncomingFile, process_uploads


def _jpeg_bytes(size: tuple[int, int] = (64, 64)) -> bytes:
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", size, (120, 120, 120)).save(buf, "JPEG")
    return buf.getvalue()


def test_readable_photo_is_analysed_not_marked_unreadable() -> None:
    stored = process_uploads([IncomingFile("p.jpg", "image/jpeg", _jpeg_bytes())], [])
    try:
        findings = media_adapter.extract_photo(stored.images[0].path)
    finally:
        stored.cleanup()
    # The real image is analysed: it must NOT be reported as unreadable.
    assert "image_unreadable" not in findings.photo_flags
    assert findings.photo_notes  # a note was produced for the evidence block


def test_missing_photo_path_falls_back_cleanly() -> None:
    # A genuinely bad path must not raise and must not escalate anything.
    findings = media_adapter.extract_photo("/no/such/file.jpg")
    assert findings.audio_flags == []
    # Either an empty result or an informational unreadable flag, never a crash.
    assert isinstance(findings.photo_flags, list)
