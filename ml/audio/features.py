"""librosa spectral features -> descriptor flags for a fault-sound clip.

The clip is decoded (CPU-only), reduced to a handful of robust spectral
statistics, and mapped by conservative thresholds to a tiny flag vocabulary.

Safety note. The hazard flags here (``grinding``/``buzzing``/``rattling``) key
``kb/safety_rules.yaml`` rule ``amb_unusual_noise``, whose verdict is
**CHECK_FIRST** — the *cautious* direction. A false positive therefore over-warns
(unplug-and-inspect advice) rather than under-warning, which is the acceptable
side to err on. Flags are coarse descriptors, never a diagnosis.

Degrades gracefully: missing librosa, a missing file, or a decode failure all
return ``{"audio_flags": [], "features": {"error": ...}}`` without raising.
"""

from __future__ import annotations

import os
from typing import Any

# Hazard flags must match kb/safety_rules.yaml `any_flag` exactly (gate matches
# by lowercase string equality). Only these route to CHECK_FIRST.
AUDIO_HAZARD_VOCAB: frozenset[str] = frozenset({"grinding", "buzzing", "rattling"})

# Informational flags: absent from the safety rules, so they describe the clip
# for retrieval/prose without ever moving the verdict.
INFO_AUDIO_FLAGS: frozenset[str] = frozenset({"silent", "clip_too_short", "clip_noisy"})

# Analysis config.
_SR = 22050  # resample target (Hz); plenty for appliance fault sounds
_MAX_SECONDS = 10.0  # cap: only the first 10 s are analysed
_MIN_SECONDS = 0.25  # shorter than this is unusable

# Conservative decision thresholds (tuned to be quiet on clean/steady sound).
_SILENCE_RMS = 0.005  # mean RMS below this == effectively silent
_BUZZ_FLATNESS = 0.08  # low flatness + low-freq dominance == tonal hum/buzz
_BUZZ_CENTROID_HZ = 900.0
_GRIND_FLATNESS = 0.30  # high flatness + bright == broadband grinding
_GRIND_ZCR = 0.12
_RATTLE_ONSET_RATE = 3.0  # onsets per second == repetitive knocking/rattle
_RATTLE_FLUX = 0.20


def _lazy_librosa():
    try:
        import librosa  # type: ignore

        return librosa
    except Exception:  # noqa: BLE001 - never crash on untrusted input/optional backend
        return None


def _load(librosa, path: str):
    """Decode mono audio, resampled and length-capped. Returns (y, sr) or None."""
    try:
        y, sr = librosa.load(path, sr=_SR, mono=True, duration=_MAX_SECONDS)
    except Exception:  # noqa: BLE001 - never crash on untrusted input/optional backend
        return None
    if y is None or getattr(y, "size", 0) == 0:
        return None
    return y, sr


def _compute_features(librosa, y, sr) -> dict[str, float]:
    import numpy as np

    duration = float(len(y) / sr) if sr else 0.0
    rms = librosa.feature.rms(y=y)[0]
    centroid = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
    flatness = librosa.feature.spectral_flatness(y=y)[0]
    bandwidth = librosa.feature.spectral_bandwidth(y=y, sr=sr)[0]
    zcr = librosa.feature.zero_crossing_rate(y=y)[0]
    flux = librosa.onset.onset_strength(y=y, sr=sr)
    try:
        onsets = librosa.onset.onset_detect(y=y, sr=sr, units="time")
        onset_rate = float(len(onsets) / duration) if duration > 0 else 0.0
    except Exception:  # noqa: BLE001 - never crash on untrusted input/optional backend
        onset_rate = 0.0
    return {
        "duration_s": round(duration, 3),
        "rms_mean": round(float(np.mean(rms)), 6),
        "rms_std": round(float(np.std(rms)), 6),
        "centroid_hz": round(float(np.mean(centroid)), 2),
        "flatness_mean": round(float(np.mean(flatness)), 5),
        "bandwidth_hz": round(float(np.mean(bandwidth)), 2),
        "zcr_mean": round(float(np.mean(zcr)), 5),
        "flux_mean": round(float(np.mean(flux)), 5),
        "onset_rate_hz": round(onset_rate, 3),
        "sr": int(sr),
    }


def _flags_from_features(f: dict[str, float]) -> list[str]:
    """Map features to descriptor flags with conservative, ordered rules."""
    flags: list[str] = []

    if f["duration_s"] < _MIN_SECONDS:
        return ["clip_too_short"]

    if f["rms_mean"] < _SILENCE_RMS:
        return ["silent"]

    # Tonal hum/buzz: low spectral flatness (peaky), energy concentrated low.
    if f["flatness_mean"] <= _BUZZ_FLATNESS and f["centroid_hz"] <= _BUZZ_CENTROID_HZ:
        flags.append("buzzing")

    # Broadband grinding: high flatness (noise-like) and bright/raspy.
    if (
        f["flatness_mean"] >= _GRIND_FLATNESS
        and f["zcr_mean"] >= _GRIND_ZCR
        and "buzzing" not in flags
    ):
        flags.append("grinding")

    # Repetitive rattling/knocking: frequent onsets + spectral flux.
    if f["onset_rate_hz"] >= _RATTLE_ONSET_RATE and f["flux_mean"] >= _RATTLE_FLUX:
        flags.append("rattling")

    return flags


def extract_audio(path: str) -> dict[str, Any]:
    """Extract untrusted audio descriptor flags + features from a clip.

    Returns ``{"audio_flags": list[str], "features": dict}`` and never raises.
    On any failure, ``audio_flags`` is empty and ``features["error"]`` explains
    why (so the pipeline keeps working in template mode).
    """
    if not path or not os.path.isfile(path):
        return {"audio_flags": [], "features": {"error": "no_audio"}}

    librosa = _lazy_librosa()
    if librosa is None:
        return {"audio_flags": [], "features": {"error": "librosa_unavailable"}}

    loaded = _load(librosa, path)
    if loaded is None:
        return {"audio_flags": [], "features": {"error": "decode_failed"}}

    y, sr = loaded
    try:
        feats = _compute_features(librosa, y, sr)
        flags = _flags_from_features(feats)
    except Exception as exc:  # noqa: BLE001 - never crash on untrusted input  # feature extraction should not take down the app
        return {"audio_flags": [], "features": {"error": f"analysis_failed: {type(exc).__name__}"}}

    return {"audio_flags": flags, "features": feats}
