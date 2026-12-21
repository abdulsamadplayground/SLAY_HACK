"""Deterministic train/val/test splits for the cleaned ORA cases (brief §16).

Two regimes, both reproducible from ``config.SEED``:

* ``random``   — stratified by outcome into train / val / test.
* ``temporal`` — test = events on/after ``TEMPORAL_TEST_FROM``; the earlier rows
  become train/val with val the *latest* slice before the cutoff, so validation
  is always strictly earlier than test (no temporal leakage). Rows with an
  unparseable ``event_date`` go to train (they cannot be placed in time).

Splits are positional integer indices into a 0..n-1 row-ordered DataFrame, so a
caller can do ``df.iloc[split.train]``. Determinism is covered by a unit test.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from . import config as C


@dataclass(frozen=True)
class Split:
    name: str
    train: np.ndarray
    val: np.ndarray
    test: np.ndarray

    def sizes(self) -> dict[str, int]:
        return {"train": len(self.train), "val": len(self.val), "test": len(self.test)}


def random_split(df: pd.DataFrame, seed: int = C.SEED) -> Split:
    """Stratified random split (test then val carved from the remainder)."""
    idx = np.arange(len(df))
    y = df["outcome"].to_numpy()
    train_val, test = train_test_split(
        idx, test_size=C.TEST_FRAC, random_state=seed, stratify=y,
    )
    val_rel = C.VAL_FRAC / (1.0 - C.TEST_FRAC)
    train, val = train_test_split(
        train_val, test_size=val_rel, random_state=seed, stratify=y[train_val],
    )
    return Split("random", np.sort(train), np.sort(val), np.sort(test))


def temporal_split(df: pd.DataFrame, seed: int = C.SEED) -> Split:
    """Time-ordered split: test is the future tail; val is the latest pre-cutoff slice."""
    idx = np.arange(len(df))
    ed = pd.to_datetime(df["event_date"], errors="coerce")
    cutoff = pd.Timestamp(C.TEMPORAL_TEST_FROM)

    test = idx[(ed >= cutoff).to_numpy(na_value=False)]
    pre = idx[(ed < cutoff).to_numpy(na_value=False)]
    undated = idx[ed.isna().to_numpy()]

    # Order the pre-cutoff rows by date; the latest VAL_FRAC becomes validation.
    pre_sorted = pre[np.argsort(ed.iloc[pre].to_numpy(), kind="stable")]
    val_rel = C.VAL_FRAC / (1.0 - C.TEST_FRAC)
    n_val = round(len(pre_sorted) * val_rel)
    val = pre_sorted[len(pre_sorted) - n_val:] if n_val else pre_sorted[:0]
    train = np.concatenate([pre_sorted[: len(pre_sorted) - n_val], undated])
    return Split("temporal", np.sort(train), np.sort(val), np.sort(test))


def get_split(df: pd.DataFrame, which: str, seed: int = C.SEED) -> Split:
    if which == "random":
        return random_split(df, seed)
    if which == "temporal":
        return temporal_split(df, seed)
    raise ValueError(f"unknown split: {which!r} (expected 'random' or 'temporal')")
