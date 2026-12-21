"""Top-level serving surface the API's ml_adapter calls.

The adapter (``services/api/fixfirst/ml_adapter.py``) imports ``ml`` and calls
``ml.retrieve(query, category, k)`` and ``ml.predict_outcome(query, category)``,
expecting the shapes documented in the S5 interface note. The S2/S3 engines live
at ``ml.retrieval.retrieve`` / ``ml.predict.predict_outcome`` with their own
signatures; these thin wrappers adapt arg order + key names to the contract
**without changing** the engines (so S2/S3 internals and tests are untouched).

All imports are kept inside the functions so ``import ml`` stays cheap and does
not pull the model stack until a prediction/retrieval is actually requested.
"""

from __future__ import annotations

from typing import Any

import ml.config as C


def retrieve(query: str, category: str | None = None, k: int = C.RETRIEVE_K) -> dict[str, Any]:
    """Similar-case retrieval in the adapter's shape.

    Returns ``{"cases": [...], "stats": {...}, "provenance": {...}}``. ``cases``
    carry ``case_id``/``snippet`` (+ category/outcome/barrier/similarity); the
    ORA index does not store country/year, so those are returned empty.
    """
    from ml.retrieval import load_default, summarize

    found = load_default().retrieve(query, k=k, category=category)
    cases = [
        {
            "case_id": c.id,
            "snippet": c.problem,
            "category": c.category,
            "country": "",
            "year": "",
            "outcome": c.outcome,
            "barrier": c.barrier or "",
            "similarity": round(float(c.similarity), 4),
        }
        for c in found
    ]
    stats = summarize(found)
    return {
        "cases": cases,
        "stats": {"n": stats["n"], "outcome_counts": stats.get("outcome_counts", {})},
        "provenance": {"index_version": C.EMB_MODEL_ID, "data_stamp": C.DATA_VERSION},
    }


def predict_outcome(query: str, category: str | None = None) -> dict[str, Any]:
    """Calibrated outcome probabilities in the adapter's shape.

    Returns ``{"probabilities", "n", "abstained", "calibrated", "provenance"}``.
    Delegates to :func:`ml.predict.predict_outcome` (the calibrated S2 model) and
    renames keys to the contract.
    """
    from ml.predict import predict_outcome as _engine

    out = _engine(query, category)
    return {
        "probabilities": out["probs"],
        "n": out["n_similar"],
        "abstained": out["abstain"],
        "calibrated": True,  # production bundle ships calibrated probabilities (S2)
        "provenance": {"model_version": out.get("model_id", ""), "data_stamp": C.DATA_VERSION},
    }
