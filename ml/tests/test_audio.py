"""Tests for ml.audio descriptor-flag extraction.

Synthesised signals exercise each heuristic. The key safety invariant: any
hazard flag emitted is in AUDIO_HAZARD_VOCAB (which routes only to CHECK_FIRST),
and the extractor never raises.
"""

from __future__ import annotations

import numpy as np
import pytest

from ml.audio import AUDIO_HAZARD_VOCAB, INFO_AUDIO_FLAGS, extract_audio

sf = pytest.importorskip("soundfile")
pytest.importorskip("librosa")

SR = 22050


def _wav(tmp_path, name, y):
    p = tmp_path / name
    sf.write(str(p), y.astype(np.float32), SR)
    return str(p)


def _tone(freq, secs=2.0, amp=0.3):
    t = np.linspace(0, secs, int(SR * secs), endpoint=False)
    return amp * np.sin(2 * np.pi * freq * t)


def test_missing_path_safe():
    out = extract_audio("")
    assert out["audio_flags"] == []
    assert out["features"]["error"] == "no_audio"
    assert extract_audio("/no/such.wav")["features"]["error"] == "no_audio"


def test_silence_flagged_silent(tmp_path):
    p = _wav(tmp_path, "sil.wav", np.zeros(int(SR * 2)))
    assert extract_audio(p)["audio_flags"] == ["silent"]


def test_low_tone_buzzing(tmp_path):
    p = _wav(tmp_path, "buzz.wav", _tone(120))
    assert "buzzing" in extract_audio(p)["audio_flags"]


def test_white_noise_grinding(tmp_path):
    rng = np.random.default_rng(0)
    p = _wav(tmp_path, "noise.wav", 0.2 * rng.standard_normal(int(SR * 2)))
    assert "grinding" in extract_audio(p)["audio_flags"]


def test_too_short_clip(tmp_path):
    p = _wav(tmp_path, "short.wav", _tone(200, secs=0.1))
    assert extract_audio(p)["audio_flags"] == ["clip_too_short"]


def test_flags_within_known_vocabulary(tmp_path):
    rng = np.random.default_rng(1)
    clips = {
        "a.wav": _tone(120),
        "b.wav": 0.2 * rng.standard_normal(int(SR * 2)),
        "c.wav": _tone(440),
        "d.wav": np.zeros(int(SR * 2)),
    }
    allowed = AUDIO_HAZARD_VOCAB | INFO_AUDIO_FLAGS
    for name, y in clips.items():
        p = _wav(tmp_path, name, y)
        flags = set(extract_audio(p)["audio_flags"])
        assert flags <= allowed


def test_features_present_and_jsonable(tmp_path):
    p = _wav(tmp_path, "f.wav", _tone(200))
    feats = extract_audio(p)["features"]
    for key in ("duration_s", "rms_mean", "centroid_hz", "flatness_mean", "zcr_mean"):
        assert key in feats
        assert isinstance(feats[key], (int, float))


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(pytest.main([__file__, "-q"]))
