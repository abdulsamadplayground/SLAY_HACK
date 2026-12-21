"""Outcome prediction serving interface (S2). Public: ``predict_outcome``.

Loads the production bundle (weights/, built by ``make train``) and the retrieval
index. Returns calibrated per-class probabilities plus an abstention decision
(brief §9.4): abstain when the evidence is too thin — too few similar cases, the
best similarity too low, or the top calibrated probability below threshold.

The diagnosis service (another worker) imports ``predict_outcome`` and
``ml.retrieval.retrieve``; numbers shown to users come from here, never the LLM.
"""
from __future__ import annotations

import json
import pickle

from . import config as C
from . import embed as _embed
from .retrieval.index import RetrievedCase, load_default, summarize

_MODEL = None
_MANIFEST: dict | None = None


def _load():
    global _MODEL, _MANIFEST
    if _MODEL is None:
        with open(C.MODELS_DIR / "production.pkl", "rb") as f:
            _MODEL = pickle.load(f)
        _MANIFEST = json.loads((C.MODELS_DIR / "production_manifest.json").read_text())
    return _MODEL, _MANIFEST


def _round_probs(outcomes, values) -> dict[str, float]:
    """Round per-class probabilities to 4 dp while keeping the sum at exactly 1.

    Rounding each class independently can make the total drift to 1.0001; the
    residual is folded into the largest class so consumers (and the API report
    invariant) always see probabilities that sum to 1.
    """
    rounded = {o: round(float(v), 4) for o, v in zip(outcomes, values)}
    residual = round(1.0 - sum(rounded.values()), 4)
    if residual:
        top = max(rounded, key=rounded.get)
        rounded[top] = round(rounded[top] + residual, 4)
    return rounded


def _abstain(top_prob: float, n_similar: int, top_sim: float, thr: dict) -> tuple[bool, list[str]]:
    reasons = []
    if n_similar < thr["min_similar"]:
        reasons.append(f"only {n_similar} similar cases (need {thr['min_similar']})")
    if top_sim < thr["min_similarity"]:
        reasons.append(f"best similarity {top_sim:.2f} < {thr['min_similarity']}")
    if top_prob < thr["min_top_prob"]:
        reasons.append(f"top probability {top_prob:.2f} < {thr['min_top_prob']}")
    return (len(reasons) > 0), reasons


def predict_outcome(query: str, category: str | None = None, k: int = C.RETRIEVE_K) -> dict:
    model, manifest = _load()
    index = load_default()
    thr = manifest["abstain"]

    qvec = _embed.embed([query])[0]
    cases: list[RetrievedCase] = index.search_vec(qvec, k=k, category=category)
    stats = summarize(cases)
    n_similar = stats["n"]
    top_sim = stats["top_similarity"] or 0.0

    X = [query] if manifest["feature"] == "text" else qvec.reshape(1, -1)
    probs = _round_probs(C.OUTCOMES, model.predict_proba(X)[0])
    predicted = max(probs, key=probs.get)
    top_prob = probs[predicted]

    abstain, reasons = _abstain(top_prob, n_similar, top_sim, thr)
    return {
        "probs": probs,
        "predicted": None if abstain else predicted,
        "top_prob": top_prob,
        "abstain": abstain,
        "abstain_reasons": reasons,
        "n_similar": n_similar,
        "top_similarity": round(top_sim, 4),
        "retrieved_summary": stats,
        "model_id": manifest["model_id"],
        "masked": manifest["masked"],
    }
