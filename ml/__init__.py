"""FixFirst offline ML package: ingestion, cleaning, retrieval, modelling.

Run modules from the repo root, e.g. `python -m ml.ingest`, `python -m ml.train`.

Public serving surface (resolved lazily to keep heavy deps off the import path).
The API's ml_adapter calls the top-level names, which match the S5 contract:

    ml.retrieve(query, category=None, k=20)   # -> {cases, stats, provenance}
    ml.predict_outcome(query, category=None)  # -> {probabilities, n, abstained, ...}

The underlying engines also remain importable directly:
    from ml.retrieval import retrieve          # engine: -> list[dict]
    from ml.predict import predict_outcome     # engine: -> dict (probs/abstain/...)
    from ml.vision import extract_photo        # untrusted photo flags + OCR text
    from ml.audio import extract_audio         # untrusted audio descriptor flags

Evidence extractors return UNTRUSTED data (flags/text) for the API to feed the
deterministic safety gate and retrieval; they never make decisions themselves.
"""

from __future__ import annotations

# Adapter-facing names (ml.retrieve / ml.predict_outcome). Resolved on first
# access so `import ml` does not import the model stack.
_LAZY = {"retrieve", "predict_outcome"}


def __getattr__(name: str):
    if name in _LAZY:
        from ml import serving

        return getattr(serving, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted({*globals(), *_LAZY})
