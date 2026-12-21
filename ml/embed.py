"""Sentence-embedding wrapper (S2): CPU-only, cached, deterministic.

Model: ``config.EMB_MODEL_ID`` (all-MiniLM-L6-v2, Apache-2.0). Embeddings are
L2-normalised so cosine similarity is a plain dot product. Corpus embeddings are
cached to ``config.EMB_CACHE_DIR`` keyed by (model id, a tag, content hash) so a
re-run does not re-encode 100k rows. Model weights live in ``config.HF_CACHE_DIR``
(gitignored); nothing here is committed.
"""
from __future__ import annotations

import hashlib
import os
import time
from collections.abc import Iterable, Sequence

import numpy as np

from . import config as C

_model = None


def get_model():
    """Lazily load the sentence encoder (first call downloads to HF_CACHE_DIR)."""
    global _model
    if _model is None:
        C.HF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("HF_HOME", str(C.HF_CACHE_DIR))
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(C.EMB_MODEL_ID, cache_folder=str(C.HF_CACHE_DIR))
    return _model


def embed(
    texts: Sequence[str],
    batch_size: int = C.EMB_BATCH_SIZE,
    normalize: bool = True,
    show_progress: bool = False,
) -> np.ndarray:
    m = get_model()
    vecs = m.encode(
        list(texts),
        batch_size=batch_size,
        normalize_embeddings=normalize,
        convert_to_numpy=True,
        show_progress_bar=show_progress,
    )
    return np.ascontiguousarray(vecs, dtype=np.float32)


def _hash_texts(texts: Iterable[str]) -> str:
    h = hashlib.sha256()
    for t in texts:
        h.update(t.encode("utf-8", "ignore"))
        h.update(b"\x00")
    return h.hexdigest()[:16]


def embed_corpus(texts: Sequence[str], tag: str, batch_size: int = C.EMB_BATCH_SIZE) -> np.ndarray:
    """Embed a corpus with a content-addressed cache. ``tag`` distinguishes variants
    (e.g. ``raw`` vs ``masked``)."""
    C.EMB_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    key = f"{C.EMB_MODEL_ID.split('/')[-1]}__{tag}__{_hash_texts(texts)}.npy"
    path = C.EMB_CACHE_DIR / key
    if path.exists():
        return np.load(path)
    vecs = embed(texts, batch_size=batch_size, show_progress=False)
    np.save(path, vecs)
    return vecs


def measure_throughput(texts: Sequence[str], batch_size: int = C.EMB_BATCH_SIZE) -> dict:
    """Encode ``texts`` once (uncached) and report CPU throughput for index sizing."""
    texts = list(texts)
    m = get_model()
    t0 = time.perf_counter()
    m.encode(texts, batch_size=batch_size, normalize_embeddings=True, convert_to_numpy=True)
    dt = time.perf_counter() - t0
    n = len(texts)
    return {
        "model_id": C.EMB_MODEL_ID,
        "n_texts": n,
        "batch_size": batch_size,
        "seconds": round(dt, 3),
        "texts_per_sec": round(n / dt, 1) if dt else None,
        "ms_per_text": round(1000 * dt / n, 3) if n else None,
    }
