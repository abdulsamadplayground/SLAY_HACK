"""Unit tests for the retrieval index (S2 acceptance)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.retrieval.index import RetrievalIndex, summarize


def _toy_index() -> RetrievalIndex:
    # 4 orthogonal-ish unit vectors in 3-D so similarity order is predictable.
    emb = np.array([
        [1.0, 0.0, 0.0],   # row 0
        [0.9, 0.1, 0.0],   # row 1 (close to row 0)
        [0.0, 1.0, 0.0],   # row 2
        [0.0, 0.0, 1.0],   # row 3
    ], dtype=np.float32)
    emb /= np.linalg.norm(emb, axis=1, keepdims=True)
    meta = pd.DataFrame({
        "id": ["a", "b", "c", "d"],
        "fixfirst_category": ["vacuum_cleaner", "vacuum_cleaner", "power_tool", "vacuum_cleaner"],
        "tier": ["deep"] * 4,
        "outcome": ["fixed", "fixed", "end_of_life", "repairable"],
        "barrier": ["", "", "No spare parts", ""],
        "problem": ["p0", "p1", "p2", "p3"],
        "event_date": ["2020-01-01"] * 4,
    })
    return RetrievalIndex.build(meta, emb)


def test_ranking_by_similarity():
    idx = _toy_index()
    q = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    res = idx.search_vec(q, k=3)
    assert [c.id for c in res] == ["a", "b", "c"] or res[0].id == "a"
    # similarities are sorted descending
    sims = [c.similarity for c in res]
    assert sims == sorted(sims, reverse=True)
    assert res[0].similarity > res[1].similarity


def test_category_filter():
    idx = _toy_index()
    q = np.array([0.0, 1.0, 0.0], dtype=np.float32)  # most similar is row 2 (power_tool)
    res = idx.search_vec(q, k=4, category="vacuum_cleaner")
    assert all(c.category == "vacuum_cleaner" for c in res)
    assert "c" not in [c.id for c in res]


def test_exclude_row_and_k_cap():
    idx = _toy_index()
    q = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    res = idx.search_vec(q, k=10, exclude_row=0)
    assert "a" not in [c.id for c in res]
    assert len(res) == 3  # k capped at candidate count


def test_summarize_counts():
    idx = _toy_index()
    res = idx.search_vec(np.array([1.0, 0.0, 0.0], dtype=np.float32), k=4)
    s = summarize(res)
    assert s["n"] == 4
    assert sum(s["outcome_counts"].values()) == 4
    assert abs(sum(s["outcome_share"].values()) - 1.0) < 1e-6
    assert s["top_similarity"] >= s["mean_similarity"]
    assert "No spare parts" in s["barriers"]  # from the end_of_life case


def test_empty_summary():
    assert summarize([])["n"] == 0
