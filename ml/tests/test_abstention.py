"""Unit tests for the abstention decision (brief §9.4, S2 acceptance)."""
from __future__ import annotations

from ml import config as C
from ml.predict import _abstain, _round_probs

THR = {
    "min_similar": C.ABSTAIN_MIN_SIMILAR,
    "min_similarity": C.ABSTAIN_MIN_SIMILARITY,
    "min_top_prob": C.ABSTAIN_MIN_TOP_PROB,
}


def test_confident_does_not_abstain():
    abstain, reasons = _abstain(top_prob=0.80, n_similar=50, top_sim=0.70, thr=THR)
    assert abstain is False
    assert reasons == []


def test_too_few_similar_cases():
    abstain, reasons = _abstain(top_prob=0.80, n_similar=5, top_sim=0.70, thr=THR)
    assert abstain is True
    assert any("similar cases" in r for r in reasons)


def test_similarity_too_low():
    abstain, reasons = _abstain(top_prob=0.80, n_similar=50, top_sim=0.10, thr=THR)
    assert abstain is True
    assert any("similarity" in r for r in reasons)


def test_top_prob_too_low():
    abstain, reasons = _abstain(top_prob=0.30, n_similar=50, top_sim=0.70, thr=THR)
    assert abstain is True
    assert any("probability" in r for r in reasons)


def test_multiple_reasons_accumulate():
    abstain, reasons = _abstain(top_prob=0.10, n_similar=1, top_sim=0.01, thr=THR)
    assert abstain is True
    assert len(reasons) == 3


def test_round_probs_sums_to_one():
    # Independent rounding of these would sum to 1.0001; helper must fix it.
    probs = _round_probs(C.OUTCOMES, [0.77077, 0.10071, 0.12861])
    assert abs(sum(probs.values()) - 1.0) < 1e-6
    assert set(probs) == set(C.OUTCOMES)


def test_round_probs_handles_clean_input():
    probs = _round_probs(C.OUTCOMES, [0.5, 0.25, 0.25])
    assert probs == {"fixed": 0.5, "repairable": 0.25, "end_of_life": 0.25}
    assert abs(sum(probs.values()) - 1.0) < 1e-6
