"""Tests for ml.vision photo evidence extraction.

Covers EXIF/GPS stripping (privacy), graceful degradation, non-escalating
quality flags, and the safety invariant that no hazard flag is emitted without
an explicit backend.
"""

from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from ml.vision import INFO_PHOTO_FLAGS, PHOTO_HAZARD_VOCAB, extract_photo, load_image_safe


def _save(tmp_path, name, arr):
    p = tmp_path / name
    Image.fromarray(arr.astype(np.uint8)).save(p)
    return str(p)


def test_empty_input_safe_defaults():
    assert extract_photo([]) == {"photo_flags": [], "ocr_text": ""}
    assert extract_photo(None) == {"photo_flags": [], "ocr_text": ""}


def test_missing_file_flags_unreadable_no_crash():
    out = extract_photo(["/no/such/file.png"])
    assert out["photo_flags"] == ["image_unreadable"]
    assert out["ocr_text"] == ""


def test_dark_and_bright_quality_flags(tmp_path):
    dark = _save(tmp_path, "dark.png", np.full((48, 48, 3), 4))
    bright = _save(tmp_path, "bright.png", np.full((48, 48, 3), 252))
    assert "image_too_dark" in extract_photo([dark])["photo_flags"]
    assert "image_too_bright" in extract_photo([bright])["photo_flags"]


def test_textured_image_emits_no_flags(tmp_path):
    rng = np.random.default_rng(0)
    img = _save(tmp_path, "tex.png", rng.integers(0, 255, (64, 64, 3)))
    assert extract_photo([img])["photo_flags"] == []


def test_exif_metadata_is_stripped(tmp_path):
    p = tmp_path / "meta.jpg"
    im = Image.fromarray(np.full((32, 32, 3), 100, np.uint8))
    exif = im.getexif()
    exif[0x0112] = 6  # orientation
    exif[0x010F] = "FixFirstCam"  # Make — stands in for any embedded metadata
    im.save(p, exif=exif)
    # Source really carried EXIF.
    assert dict(Image.open(p).getexif()) != {}
    # Loaded copy carries none (fresh pixels, no EXIF, so no GPS either).
    clean = load_image_safe(str(p))
    assert clean is not None
    assert dict(clean.getexif()) == {}
    assert "exif" not in clean.info


def test_no_hazard_flag_without_backend(tmp_path):
    """Safety invariant: heuristics must never emit a gate-escalating flag."""
    rng = np.random.default_rng(1)
    cases = [
        np.full((40, 40, 3), 2),
        np.full((40, 40, 3), 254),
        np.full((40, 40, 3), 128),
        rng.integers(0, 255, (40, 40, 3)),
    ]
    for i, arr in enumerate(cases):
        p = _save(tmp_path, f"c{i}.png", arr)
        flags = set(extract_photo([p])["photo_flags"])
        assert flags.isdisjoint(PHOTO_HAZARD_VOCAB)
        assert flags <= INFO_PHOTO_FLAGS


def test_hazard_backend_filtered_to_vocab(tmp_path):
    img = _save(tmp_path, "b.png", np.full((32, 32, 3), 100))

    def backend(_im):
        return ["SCORCH_MARKS", "not_a_real_flag", "exposed_wiring"]

    flags = extract_photo([img], hazard_backend=backend)["photo_flags"]
    assert "scorch_marks" in flags  # known, lowercased
    assert "exposed_wiring" in flags
    assert "not_a_real_flag" not in flags  # unknown dropped


def test_backend_exception_is_swallowed(tmp_path):
    img = _save(tmp_path, "e.png", np.full((32, 32, 3), 100))

    def boom(_im):
        raise RuntimeError("backend failed")

    out = extract_photo([img], hazard_backend=boom, ocr_backend=boom)
    assert out["photo_flags"].count("scorch_marks") == 0  # no crash, no bad flag
    assert out["ocr_text"] == ""


def test_ocr_backend_passthrough(tmp_path):
    img = _save(tmp_path, "o.png", np.full((32, 32, 3), 100))
    out = extract_photo([img], ocr_backend=lambda _im: "Model X200  230V")
    assert out["ocr_text"] == "Model X200  230V"


def test_multiple_paths_dedupe_flags(tmp_path):
    dark1 = _save(tmp_path, "d1.png", np.full((40, 40, 3), 3))
    dark2 = _save(tmp_path, "d2.png", np.full((40, 40, 3), 3))
    flags = extract_photo([dark1, dark2])["photo_flags"]
    assert flags.count("image_too_dark") == 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(pytest.main([__file__, "-q"]))
