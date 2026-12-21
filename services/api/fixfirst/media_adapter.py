"""Thin, tolerant adapter over the ml vision + audio extractors.

The ml layer owns feature extraction; this adapter only calls it and normalises
the result. Documented contract the ml worker implements (see the shared note
``s8-media-adapter-contract.md``):

    ml.vision.extract_photo(paths: Sequence[str]) -> dict
        { "photo_flags": list[str], "ocr_text": str }
    ml.audio.extract_audio(path: str) -> dict
        { "audio_flags": list[str], "descriptor": str }

``photo_flags`` / ``audio_flags`` use the safety-gate flag vocabulary (e.g.
``scorch_marks``, ``exposed_wiring``, ``swollen_battery``; ``grinding``,
``rattling``, ``buzzing``). They are POSITIVE, untrusted detector evidence: the
deterministic safety gate may only escalate on them, never de-escalate, and
``ocr_text`` is treated as untrusted data (never as instructions).

If the ml module/function is absent or raises (artefacts not built yet, no
model), extraction returns empty — the pipeline still produces a valid report.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger("fixfirst.media_adapter")


@dataclass
class MediaFindings:
    photo_flags: list[str] = field(default_factory=list)
    audio_flags: list[str] = field(default_factory=list)
    ocr_text: str = ""
    audio_descriptor: str = ""
    # Per-file notes for the report's evidence block (all marked unverified).
    photo_notes: list[str] = field(default_factory=list)


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _str_list(raw: Any) -> list[str]:
    if not isinstance(raw, (list, tuple)):
        return []
    out: list[str] = []
    for item in raw:
        s = str(item).strip()
        if s:
            out.append(s)
    return out


def _import(submodule: str) -> Any | None:
    try:
        mod = __import__(f"ml.{submodule}", fromlist=[submodule])
        return mod
    except Exception as exc:  # noqa: BLE001 - optional; fall back cleanly
        logger.info("ml.%s unavailable, skipping extraction: %s", submodule, exc)
        return None


def extract_photo(path: str) -> MediaFindings:
    vision = _import("vision")
    if vision is None or not hasattr(vision, "extract_photo"):
        return MediaFindings()
    try:
        # ml.vision.extract_photo takes a SEQUENCE of paths; a bare string would
        # be iterated character-by-character and reported as unreadable.
        raw = vision.extract_photo([path])
    except Exception as exc:  # noqa: BLE001 - never let extraction break intake
        logger.warning("vision.extract_photo failed, skipping: %s", exc)
        return MediaFindings()
    flags = _str_list(_get(raw, "photo_flags"))
    ocr = str(_get(raw, "ocr_text", "") or "")
    note = ", ".join(flags) if flags else "no safety-relevant features detected"
    return MediaFindings(photo_flags=flags, ocr_text=ocr, photo_notes=[note])


def extract_audio(path: str) -> MediaFindings:
    audio = _import("audio")
    if audio is None or not hasattr(audio, "extract_audio"):
        return MediaFindings()
    try:
        raw = audio.extract_audio(path)
    except Exception as exc:  # noqa: BLE001 - never let extraction break intake
        logger.warning("audio.extract_audio failed, skipping: %s", exc)
        return MediaFindings()
    flags = _str_list(_get(raw, "audio_flags"))
    descriptor = str(_get(raw, "descriptor", "") or "")
    return MediaFindings(audio_flags=flags, audio_descriptor=descriptor)


def merge(findings: list[MediaFindings]) -> MediaFindings:
    """Combine findings across files, de-duplicating flags (order preserved)."""
    photo_flags: list[str] = []
    audio_flags: list[str] = []
    ocr_parts: list[str] = []
    photo_notes: list[str] = []
    descriptor = ""
    for f in findings:
        for fl in f.photo_flags:
            if fl not in photo_flags:
                photo_flags.append(fl)
        for fl in f.audio_flags:
            if fl not in audio_flags:
                audio_flags.append(fl)
        if f.ocr_text:
            ocr_parts.append(f.ocr_text)
        photo_notes.extend(f.photo_notes)
        if f.audio_descriptor and not descriptor:
            descriptor = f.audio_descriptor
    return MediaFindings(
        photo_flags=photo_flags,
        audio_flags=audio_flags,
        ocr_text="\n".join(ocr_parts),
        audio_descriptor=descriptor,
        photo_notes=photo_notes,
    )
