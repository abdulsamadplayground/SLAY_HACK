"""Similar-case retrieval over the cleaned ORA corpus (S2).

Exact cosine search with NumPy (embeddings are L2-normalised, so cosine == dot
product). The corpus is ~100k rows × 384 dims (~150 MB float32); a full matmul
per query is a few milliseconds on CPU — a FAISS/ANN index is unnecessary at this
scale and adds a build dependency, so we keep it dependency-light and exact
(decision recorded in ADR-11). The public surface is ``retrieve(query, k)`` in
``ml.retrieval``.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .. import config as C
from .. import embed as _embed

_META_COLS = ["id", "fixfirst_category", "tier", "outcome", "barrier", "problem", "event_date"]


@dataclass(frozen=True)
class RetrievedCase:
    row: int
    similarity: float
    id: str
    category: str
    outcome: str
    barrier: str
    problem: str

    def as_dict(self) -> dict:
        return {
            "id": self.id,
            "similarity": round(self.similarity, 4),
            "category": self.category,
            "outcome": self.outcome,
            "barrier": self.barrier or "",
            "problem": self.problem,
        }


class RetrievalIndex:
    def __init__(self, embeddings: np.ndarray, meta: pd.DataFrame, manifest: dict):
        if len(embeddings) != len(meta):
            raise ValueError("embeddings and meta length mismatch")
        self.emb = np.ascontiguousarray(embeddings, dtype=np.float32)
        self.meta = meta.reset_index(drop=True)
        self.manifest = manifest
        self._cat = self.meta["fixfirst_category"].to_numpy()

    def __len__(self) -> int:
        return len(self.meta)

    def search_vec(
        self, qvec: np.ndarray, k: int = C.RETRIEVE_K, category: str | None = None,
        exclude_row: int | None = None,
    ) -> list[RetrievedCase]:
        q = qvec.astype(np.float32).ravel()
        q = q / (np.linalg.norm(q) or 1.0)
        sims = self.emb @ q  # cosine, since both normalised

        mask = np.ones(len(sims), dtype=bool)
        # Restrict to the device category when it is one we actually index as its own.
        if category and category in (C.DEEP_CATEGORIES + C.OPTIONAL_CATEGORIES):
            mask &= self._cat == category
        if exclude_row is not None and 0 <= exclude_row < len(mask):
            mask[exclude_row] = False

        cand = np.flatnonzero(mask)
        if cand.size == 0:
            return []
        cand_sims = sims[cand]
        k = min(k, cand.size)
        top = cand[np.argpartition(-cand_sims, k - 1)[:k]]
        top = top[np.argsort(-sims[top])]
        return [self._case(int(i), float(sims[i])) for i in top]

    def retrieve(self, query: str, k: int = C.RETRIEVE_K, category: str | None = None) -> list[RetrievedCase]:
        qvec = _embed.embed([query])[0]
        return self.search_vec(qvec, k=k, category=category)

    def _case(self, row: int, sim: float) -> RetrievedCase:
        r = self.meta.iloc[row]
        return RetrievedCase(
            row=row, similarity=sim, id=str(r["id"]), category=str(r["fixfirst_category"]),
            outcome=str(r["outcome"]), barrier=str(r.get("barrier") or ""),
            problem=str(r["problem"]),
        )

    # --- persistence ---
    def save(self, directory=C.INDEX_DIR) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        np.save(directory / "embeddings.npy", self.emb)
        self.meta.to_parquet(directory / "meta.parquet", index=False)
        (directory / "manifest.json").write_text(json.dumps(self.manifest, indent=2))

    @classmethod
    def load(cls, directory=C.INDEX_DIR) -> RetrievalIndex:
        emb = np.load(directory / "embeddings.npy")
        meta = pd.read_parquet(directory / "meta.parquet")
        manifest = json.loads((directory / "manifest.json").read_text())
        return cls(emb, meta, manifest)

    @classmethod
    def build(cls, df: pd.DataFrame, embeddings: np.ndarray) -> RetrievalIndex:
        meta = df[[c for c in _META_COLS if c in df.columns]].copy()
        manifest = {
            "model_id": C.EMB_MODEL_ID,
            "data_version": C.DATA_VERSION,
            "n_rows": len(df),
            "dim": int(embeddings.shape[1]),
        }
        return cls(embeddings, meta, manifest)


def summarize(cases: list[RetrievedCase]) -> dict:
    """Code-computed stats over a retrieved set (numbers for the report, not the LLM)."""
    n = len(cases)
    if n == 0:
        return {"n": 0, "outcome_counts": {}, "outcome_share": {}, "top_similarity": None,
                "mean_similarity": None, "barriers": {}}
    outc = {o: 0 for o in C.OUTCOMES}
    barriers: dict[str, int] = {}
    sims = []
    for c in cases:
        outc[c.outcome] = outc.get(c.outcome, 0) + 1
        sims.append(c.similarity)
        if c.outcome == "end_of_life" and c.barrier:
            barriers[c.barrier] = barriers.get(c.barrier, 0) + 1
    return {
        "n": n,
        "outcome_counts": outc,
        "outcome_share": {o: round(outc[o] / n, 4) for o in outc},
        "top_similarity": round(max(sims), 4),
        "mean_similarity": round(float(np.mean(sims)), 4),
        "barriers": dict(sorted(barriers.items(), key=lambda kv: -kv[1])),
    }


# --- module-level default-index singleton -------------------------------------
_INDEX: RetrievalIndex | None = None


def load_default() -> RetrievalIndex:
    global _INDEX
    if _INDEX is None:
        _INDEX = RetrievalIndex.load()
    return _INDEX


def retrieve(query: str, k: int = C.RETRIEVE_K, category: str | None = None) -> list[dict]:
    """Public retrieval entry point for the diagnosis service.

    Returns a list of plain dicts (similarity, category, outcome, barrier, problem),
    highest similarity first.
    """
    return [c.as_dict() for c in load_default().retrieve(query, k=k, category=category)]
