"""Thin, tolerant adapter over the ml package's retrieval + outcome model.

The ml interfaces (`ml.retrieve`, `ml.predict_outcome`) land via a separate
branch (see the shared note `s5-ml-adapter-contract.md`). This adapter imports
`ml` lazily and normalises whatever shape it returns (dict OR object) into the
dataclasses below. If `ml` is absent or raises (e.g. model/index artefacts not
built yet), it returns an EMPTY retrieval and an ABSTAINED prediction so the
pipeline still produces a valid report in template mode.

Numbers here come only from ml; the pipeline injects them into the report.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger("fixfirst.ml_adapter")

_OUTCOMES = ("fixed", "repairable", "end_of_life")


@dataclass
class RetrievedCase:
    case_id: str
    snippet: str = ""
    category: str = ""
    country: str = ""
    year: int | None = None
    outcome: str | None = None
    barrier: str = ""
    similarity: float = 0.0


@dataclass
class RetrievalResult:
    cases: list[RetrievedCase] = field(default_factory=list)
    sample_size: int = 0
    outcome_counts: dict[str, int] = field(default_factory=dict)
    index_version: str | None = None
    data_stamp: str | None = None

    @property
    def case_ids(self) -> set[str]:
        return {c.case_id for c in self.cases}


@dataclass
class OutcomePrediction:
    abstained: bool = True
    calibrated: bool = False
    probabilities: dict[str, float] | None = None
    sample_size: int = 0
    model_version: str | None = None
    data_stamp: str | None = None


def _get(obj: Any, key: str, default: Any = None) -> Any:
    """Read `key` from a dict or an attribute from an object."""
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _import_ml() -> Any | None:
    try:
        import ml

        return ml
    except Exception as exc:  # noqa: BLE001 - optional; fall back cleanly
        logger.info("ml package unavailable, using fallback: %s", exc)
        return None


def _normalise_case(raw: Any) -> RetrievedCase | None:
    cid = _get(raw, "case_id") or _get(raw, "id")
    if cid is None:
        return None
    year = _get(raw, "year")
    try:
        year = int(year) if year is not None else None
    except (TypeError, ValueError):
        year = None
    outcome = _get(raw, "outcome")
    if outcome not in _OUTCOMES:
        outcome = None
    try:
        similarity = float(_get(raw, "similarity", 0.0) or 0.0)
    except (TypeError, ValueError):
        similarity = 0.0
    return RetrievedCase(
        case_id=str(cid),
        snippet=str(_get(raw, "snippet", "") or ""),
        category=str(_get(raw, "category", "") or ""),
        country=str(_get(raw, "country", "") or ""),
        year=year,
        outcome=outcome,
        barrier=str(_get(raw, "barrier", "") or ""),
        similarity=similarity,
    )


def _counts_from_cases(cases: list[RetrievedCase]) -> dict[str, int]:
    counts = {o: 0 for o in _OUTCOMES}
    for c in cases:
        if c.outcome in counts:
            counts[c.outcome] += 1
    return counts


def retrieve(query: str, category: str, k: int = 20) -> RetrievalResult:
    """Return top-k similar cases + stats, or an empty result on fallback."""
    ml = _import_ml()
    if ml is None or not hasattr(ml, "retrieve"):
        return RetrievalResult()
    try:
        raw = ml.retrieve(query, category, k)
    except TypeError:
        # tolerate a (query, k) signature
        try:
            raw = ml.retrieve(query, k)
        except Exception as exc:  # noqa: BLE001
            logger.warning("ml.retrieve failed, falling back: %s", exc)
            return RetrievalResult()
    except Exception as exc:  # noqa: BLE001
        logger.warning("ml.retrieve failed, falling back: %s", exc)
        return RetrievalResult()

    raw_cases = _get(raw, "cases", []) or []
    cases = [c for c in (_normalise_case(rc) for rc in raw_cases) if c is not None]
    stats = _get(raw, "stats", {}) or {}
    sample_size = _get(stats, "n")
    if sample_size is None:
        sample_size = len(cases)
    counts = _get(stats, "outcome_counts") or _counts_from_cases(cases)
    prov = _get(raw, "provenance", {}) or {}
    return RetrievalResult(
        cases=cases,
        sample_size=int(sample_size),
        outcome_counts={o: int(counts.get(o, 0)) for o in _OUTCOMES},
        index_version=_get(prov, "index_version"),
        data_stamp=_get(prov, "data_stamp"),
    )


def predict_outcome(query: str, category: str) -> OutcomePrediction:
    """Return a calibrated outcome prediction, or an abstained one on fallback."""
    ml = _import_ml()
    if ml is None or not hasattr(ml, "predict_outcome"):
        return OutcomePrediction(abstained=True)
    try:
        raw = ml.predict_outcome(query, category)
    except Exception as exc:  # noqa: BLE001
        logger.warning("ml.predict_outcome failed, abstaining: %s", exc)
        return OutcomePrediction(abstained=True)

    probs_raw = _get(raw, "probabilities")
    probabilities = None
    if isinstance(probs_raw, dict) and all(o in probs_raw for o in _OUTCOMES):
        try:
            probabilities = {o: float(probs_raw[o]) for o in _OUTCOMES}
        except (TypeError, ValueError):
            probabilities = None
    abstained = bool(_get(raw, "abstained", probabilities is None))
    prov = _get(raw, "provenance", {}) or {}
    return OutcomePrediction(
        abstained=abstained,
        calibrated=bool(_get(raw, "calibrated", False)),
        probabilities=None if abstained else probabilities,
        sample_size=int(_get(raw, "n", 0) or 0),
        model_version=_get(prov, "model_version"),
        data_stamp=_get(prov, "data_stamp"),
    )
