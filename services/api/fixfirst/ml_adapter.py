"""Thin, tolerant adapter over the ml package's retrieval + outcome model.

Real ml interfaces (merged):
    ml.retrieval.retrieve(query, k=20, category=None) -> list[dict]
        each: {id, similarity, category, outcome, barrier, problem}
    ml.predict.predict_outcome(query, category=None, k=20) -> dict
        {probs, predicted, top_prob, abstain, abstain_reasons, n_similar,
         top_similarity, retrieved_summary, model_id, masked}

This adapter imports them lazily and normalises whatever shape they return
(dict OR object) into the dataclasses below, tolerating key aliases so it keeps
working if the ml layer tweaks names. If ml is absent or raises (e.g. model/
index artefacts not built yet), it returns an EMPTY retrieval and an ABSTAINED
prediction so the pipeline still produces a valid report in template mode.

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


def _resolve(path: str) -> Any | None:
    """Resolve a dotted ml callable (e.g. 'retrieval.retrieve'), tolerating a
    top-level alias (e.g. 'ml.retrieve'). Returns the callable or None."""
    head, _, attr = path.partition(".")
    # Preferred: ml.<submodule>.<attr>
    try:
        mod = __import__(f"ml.{head}", fromlist=[head])
        fn = getattr(mod, attr, None)
        if callable(fn):
            return fn
    except Exception as exc:  # noqa: BLE001 - optional; fall back cleanly
        logger.info("ml.%s unavailable: %s", head, exc)
    # Fallback: a top-level alias ml.<attr>
    try:
        import ml

        fn = getattr(ml, attr, None)
        if callable(fn):
            return fn
    except Exception as exc:  # noqa: BLE001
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
    # ml's retrieve exposes the case text as `problem`; older shape used `snippet`.
    snippet = _get(raw, "snippet")
    if snippet is None:
        snippet = _get(raw, "problem", "")
    return RetrievedCase(
        case_id=str(cid),
        snippet=str(snippet or ""),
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
    fn = _resolve("retrieval.retrieve")
    if fn is None:
        return RetrievalResult()
    try:
        raw = fn(query, k=k, category=category)
    except TypeError:
        # tolerate a positional-only signature
        try:
            raw = fn(query, k, category)
        except Exception as exc:  # noqa: BLE001
            logger.warning("ml retrieve failed, falling back: %s", exc)
            return RetrievalResult()
    except Exception as exc:  # noqa: BLE001
        logger.warning("ml retrieve failed, falling back: %s", exc)
        return RetrievalResult()

    # ml.retrieve returns a plain list[dict]; tolerate a wrapped {cases, stats}.
    raw_cases = raw if isinstance(raw, (list, tuple)) else (_get(raw, "cases", []) or [])
    cases = [c for c in (_normalise_case(rc) for rc in raw_cases) if c is not None]
    stats = _get(raw, "stats", {}) if not isinstance(raw, (list, tuple)) else {}
    stats = stats or {}
    sample_size = _get(stats, "n")
    if sample_size is None:
        sample_size = len(cases)
    counts = _get(stats, "outcome_counts") or _counts_from_cases(cases)
    prov = _get(raw, "provenance", {}) or {} if not isinstance(raw, (list, tuple)) else {}
    return RetrievalResult(
        cases=cases,
        sample_size=int(sample_size),
        outcome_counts={o: int(counts.get(o, 0)) for o in _OUTCOMES},
        index_version=_get(prov, "index_version"),
        data_stamp=_get(prov, "data_stamp"),
    )


def predict_outcome(query: str, category: str) -> OutcomePrediction:
    """Return a calibrated outcome prediction, or an abstained one on fallback."""
    fn = _resolve("predict.predict_outcome")
    if fn is None:
        return OutcomePrediction(abstained=True)
    try:
        raw = fn(query, category)
    except Exception as exc:  # noqa: BLE001
        logger.warning("ml predict_outcome failed, abstaining: %s", exc)
        return OutcomePrediction(abstained=True)

    # ml exposes `probs`; tolerate the alias `probabilities`.
    probs_raw = _get(raw, "probs")
    if probs_raw is None:
        probs_raw = _get(raw, "probabilities")
    probabilities = None
    if isinstance(probs_raw, dict) and all(o in probs_raw for o in _OUTCOMES):
        try:
            probabilities = {o: float(probs_raw[o]) for o in _OUTCOMES}
        except (TypeError, ValueError):
            probabilities = None
    # ml exposes `abstain`; tolerate the alias `abstained`.
    abstain_raw = _get(raw, "abstain")
    if abstain_raw is None:
        abstain_raw = _get(raw, "abstained", probabilities is None)
    abstained = bool(abstain_raw)
    # sample size: `n_similar` (ml) or `n` (alias); else from retrieved summary.
    sample_size = _get(raw, "n_similar")
    if sample_size is None:
        sample_size = _get(raw, "n")
    if sample_size is None:
        sample_size = _get(_get(raw, "retrieved_summary", {}) or {}, "n", 0)
    prov = _get(raw, "provenance", {}) or {}
    return OutcomePrediction(
        abstained=abstained,
        calibrated=bool(_get(raw, "calibrated", False)),
        probabilities=None if abstained else probabilities,
        sample_size=int(sample_size or 0),
        model_version=_get(raw, "model_id") or _get(prov, "model_version"),
        data_stamp=_get(prov, "data_stamp"),
    )
