"""Turn an :class:`IntakeRequest` into gate :class:`Evidence` and a retrieval
query string.

The query string is what retrieval/prediction embed. Flags and OCR text are
appended as plain descriptors so they inform retrieval, but they remain
untrusted data (the safety gate, not this text, decides the verdict).
"""

from __future__ import annotations

from fixfirst.safety import Evidence
from fixfirst.schema import IntakeRequest


def build_evidence(intake: IntakeRequest) -> Evidence:
    return Evidence(
        category=intake.category,
        user_text=intake.text or "",
        ocr_text=intake.ocr_text or "",
        photo_flags=list(intake.photo_flags),
        audio_flags=list(intake.audio_flags),
    )


def build_query(intake: IntakeRequest) -> str:
    """Compose the retrieval query from the user's words + evidence descriptors."""
    parts: list[str] = []
    if intake.text:
        parts.append(intake.text.strip())
    if intake.ocr_text:
        parts.append(f"label text: {intake.ocr_text.strip()}")
    descriptors = [*intake.photo_flags, *intake.audio_flags]
    if descriptors:
        parts.append("observations: " + ", ".join(d.replace("_", " ") for d in descriptors))
    return "\n".join(parts).strip()
