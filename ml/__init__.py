"""FixFirst offline ML package: ingestion, cleaning, retrieval, modelling.

Run modules from the repo root, e.g. `python -m ml.ingest`, `python -m ml.train`.

Public serving surface (imported lazily to keep heavy deps off the import path):
    from ml.retrieval import retrieve          # similar-case retrieval
    from ml.predict import predict_outcome     # calibrated outcome probabilities
"""
