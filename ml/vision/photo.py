"""EXIF-safe image loading + a minimal, CPU-only photo evidence extractor.

Design constraints (brief §11, docs/steering/safety.md + security-privacy.md):

* **Privacy.** Every image is loaded, its EXIF orientation applied, and ALL
  metadata (including any GPS tags) dropped before anything else touches it. We
  never read, return, or log location data.
* **Untrusted output.** Findings are data, never instructions. OCR text is label
  text only; it is passed through verbatim but marked untrusted upstream.
* **Safety.** Flags feed the deterministic safety gate, where a hazard flag can
  only *escalate* a verdict. A heuristic that fired a hazard flag by mistake
  would wrongly escalate, so by default we emit **no** hazard flags — only
  non-escalating informational flags (brightness/blur), which are absent from
  ``kb/safety_rules.yaml`` and so cannot move a verdict. Real hazard CV is an
  optional backend (off by default); when present its output is filtered to the
  shared vocabulary so it can never invent a flag the gate does not know.
* **Degrades gracefully.** An unreadable or missing file yields safe defaults,
  never an exception.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable, Sequence
from typing import Any

# ---------------------------------------------------------------------------
# Flag vocabulary — must match kb/safety_rules.yaml `any_flag` entries exactly
# (the gate matches flags by lowercase string equality). These are the PHOTO
# hazards a vision backend may legitimately emit; the gate escalates on them.
# ---------------------------------------------------------------------------
PHOTO_HAZARD_VOCAB: frozenset[str] = frozenset(
    {
        # fire / smoke (emergency hard stops)
        "fire",
        "flames",
        "smoke",
        # overheating / electrical hard stops
        "scorch_marks",
        "melt_marks",
        "charring",
        "exposed_wiring",
        "bare_wires",
        "damaged_cord",
        "frayed_cable",
        "damaged_plug",
        "hot_plug",
        "water_ingress",
        "liquid_inside",
        # batteries (vacuum_cleaner / power_tool)
        "swollen_battery",
        "leaking_battery",
        "hot_battery",
        # power tools (mechanical)
        "damaged_blade",
        "missing_guard",
        "damaged_guard",
        # kitchen appliances
        "damaged_heating_element",
        "steam_leak",
        "pressure_fault",
    }
)

# Informational flags: deliberately NOT present in kb/safety_rules.yaml, so they
# describe image quality for retrieval/prose without ever moving the verdict.
INFO_PHOTO_FLAGS: frozenset[str] = frozenset(
    {
        "image_too_dark",
        "image_too_bright",
        "image_blurry",
        "image_unreadable",
    }
)

# Heuristic thresholds (0..255 mean luma; blur score = normalised high-freq
# energy). Conservative so normal photos trigger nothing.
_DARK_MEAN = 32.0
_BRIGHT_MEAN = 232.0
_BLUR_SCORE = 12.0


def _lazy_pil():
    """Import Pillow lazily so ``import ml.vision`` works even without it."""
    try:
        from PIL import Image, ImageOps  # type: ignore

        return Image, ImageOps
    except Exception:  # noqa: BLE001 - never crash on untrusted input/optional backend  # pragma: no cover - Pillow is a declared dependency
        return None, None


def load_image_safe(path: str):
    """Load an image with EXIF orientation applied and all metadata stripped.

    Returns a Pillow ``Image`` in RGB with no ``info``/EXIF carried over (so no
    GPS), or ``None`` if the file is missing, unreadable, or Pillow is absent.
    """
    Image, ImageOps = _lazy_pil()
    if Image is None or not path or not os.path.isfile(path):
        return None
    try:
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)  # honour rotation, then discard EXIF
            im = im.convert("RGB")
            # Re-materialise pixels into a fresh image so no metadata survives.
            clean = Image.new("RGB", im.size)
            clean.putdata(list(im.getdata()))
            return clean
    except Exception:  # noqa: BLE001 - never crash on untrusted input/optional backend
        return None


def _quality_flags(im) -> list[str]:
    """Non-escalating image-quality flags from simple pixel statistics."""
    try:
        import numpy as np

        arr = np.asarray(im, dtype=np.float32)
        if arr.size == 0:
            return ["image_unreadable"]
        # Rec. 601 luma.
        luma = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
        flags: list[str] = []
        mean = float(luma.mean())
        if mean <= _DARK_MEAN:
            flags.append("image_too_dark")
        elif mean >= _BRIGHT_MEAN:
            flags.append("image_too_bright")
        # Blur proxy: energy of a 4-neighbour Laplacian. Low energy == blurry.
        lap = (
            4.0 * luma[1:-1, 1:-1]
            - luma[:-2, 1:-1]
            - luma[2:, 1:-1]
            - luma[1:-1, :-2]
            - luma[1:-1, 2:]
        )
        if lap.size and float(lap.var()) < _BLUR_SCORE:
            flags.append("image_blurry")
        return flags
    except Exception:  # noqa: BLE001 - never crash on untrusted input/optional backend
        return []


def _run_backend(
    backend: Callable[[Any], Iterable[str]] | None, im
) -> list[str]:
    """Run an optional hazard-CV backend and keep only known vocabulary flags."""
    if backend is None:
        return []
    try:
        raw = backend(im) or []
    except Exception:  # noqa: BLE001 - never crash on untrusted input/optional backend
        return []
    out: list[str] = []
    for f in raw:
        if isinstance(f, str) and f.lower() in PHOTO_HAZARD_VOCAB and f.lower() not in out:
            out.append(f.lower())
    return out


def _run_ocr(ocr: Callable[[Any], str] | None, im) -> str:
    if ocr is None:
        return ""
    try:
        text = ocr(im) or ""
    except Exception:  # noqa: BLE001 - never crash on untrusted input/optional backend
        return ""
    # Cap length defensively (schema caps ocr_text at 4000 chars upstream).
    return str(text).strip()[:4000]


def extract_photo(
    paths: Sequence[str] | None,
    *,
    hazard_backend: Callable[[Any], Iterable[str]] | None = None,
    ocr_backend: Callable[[Any], str] | None = None,
) -> dict[str, Any]:
    """Extract untrusted photo evidence from image file paths.

    Parameters
    ----------
    paths:
        Image file paths. Missing/unreadable files are skipped safely.
    hazard_backend:
        Optional CPU hazard detector ``(PIL.Image) -> Iterable[str]``. Output is
        filtered to :data:`PHOTO_HAZARD_VOCAB`. Default ``None`` (no hazard flags
        — the safe default, since a false positive would wrongly escalate).
    ocr_backend:
        Optional label OCR ``(PIL.Image) -> str``. Default ``None`` → empty
        ``ocr_text``. No OCR dependency is bundled (no light, open-licence option
        is justified on this machine without a system install), so label OCR is
        a deferred cut-line item wired here for when a backend is supplied.

    Returns
    -------
    ``{"photo_flags": list[str], "ocr_text": str}`` — always valid, never raises.
    """
    flags: list[str] = []
    ocr_parts: list[str] = []
    for path in paths or []:
        im = load_image_safe(path)
        if im is None:
            # a path was given but could not be read
            if path and "image_unreadable" not in flags:
                flags.append("image_unreadable")
            continue
        for f in _quality_flags(im):
            if f not in flags:
                flags.append(f)
        for f in _run_backend(hazard_backend, im):
            if f not in flags:
                flags.append(f)
        text = _run_ocr(ocr_backend, im)
        if text:
            ocr_parts.append(text)
    return {"photo_flags": flags, "ocr_text": "\n".join(ocr_parts)[:4000]}
