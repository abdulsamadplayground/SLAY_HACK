"""Audio evidence extraction (brief Must: optional short audio clip).

Public surface::

    from ml.audio import extract_audio
    extract_audio(path) -> {"audio_flags": list[str], "features": dict}

CPU-only, librosa-based spectral descriptors mapped to a small flag vocabulary
that aligns with ``kb/safety_rules.yaml`` (grinding/buzzing/rattling route the
deterministic gate to CHECK_FIRST). Everything returned is UNTRUSTED data and is
never an instruction. Degrades gracefully: an undecodable clip or a missing
librosa yields safe empty flags plus an explanatory ``features`` note, never an
exception.
"""

from __future__ import annotations

from ml.audio.features import AUDIO_HAZARD_VOCAB, INFO_AUDIO_FLAGS, extract_audio

__all__ = ["AUDIO_HAZARD_VOCAB", "INFO_AUDIO_FLAGS", "extract_audio"]
