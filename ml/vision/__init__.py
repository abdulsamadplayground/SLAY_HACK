"""Photo evidence extraction (brief Must: optional photo input).

Public surface::

    from ml.vision import extract_photo
    extract_photo(paths) -> {"photo_flags": list[str], "ocr_text": str}

Everything returned is UNTRUSTED data. ``photo_flags`` are detector findings the
safety gate may key off; ``ocr_text`` is label text and is never an instruction.
CPU-only. Real hazard CV and OCR are optional backends (off by default); with no
backend the extractor still loads images EXIF-safely, strips GPS, and emits only
non-escalating informational flags.
"""

from __future__ import annotations

from ml.vision.photo import (
    INFO_PHOTO_FLAGS,
    PHOTO_HAZARD_VOCAB,
    extract_photo,
    load_image_safe,
)

__all__ = [
    "INFO_PHOTO_FLAGS",
    "PHOTO_HAZARD_VOCAB",
    "extract_photo",
    "load_image_safe",
]
