"""Classification metrics for outcome models (S2 selection + S3 eval).

All metrics operate on calibrated probability matrices aligned to ``config.OUTCOMES``
column order. Nothing here invents numbers; every value is computed from supplied
predictions and labels. Bootstrap CIs are seeded for reproducibility.
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import accuracy_score, f1_score

from . import config as C

_EPS = 1e-15
CLASSES = list(C.OUTCOMES)
_CLASS_IDX = {c: i for i, c in enumerate(CLASSES)}


def _as_proba(P: np.ndarray) -> np.ndarray:
    P = np.clip(np.asarray(P, dtype=np.float64), _EPS, 1.0)
    return P / P.sum(axis=1, keepdims=True)


def log_loss_(y_true: np.ndarray, P: np.ndarray) -> float:
    """Multiclass cross-entropy. Computed directly against config.OUTCOMES column
    order — sklearn's log_loss assumes *sorted* label columns regardless of its
    `labels` argument, which would silently mis-score our CLASSES-ordered matrices."""
    P = _as_proba(P)
    yi = np.fromiter((_CLASS_IDX[c] for c in y_true), dtype=np.intp, count=len(y_true))
    return float(-np.mean(np.log(P[np.arange(len(yi)), yi])))


def macro_f1(y_true: np.ndarray, P: np.ndarray) -> float:
    y_pred = np.asarray(CLASSES)[np.argmax(P, axis=1)]
    return float(f1_score(y_true, y_pred, labels=CLASSES, average="macro", zero_division=0))


def accuracy(y_true: np.ndarray, P: np.ndarray) -> float:
    y_pred = np.asarray(CLASSES)[np.argmax(P, axis=1)]
    return float(accuracy_score(y_true, y_pred))


def brier_multiclass(y_true: np.ndarray, P: np.ndarray) -> float:
    """Mean squared error between one-hot labels and predicted probabilities."""
    P = _as_proba(P)
    Y = np.zeros_like(P)
    idx = {c: i for i, c in enumerate(CLASSES)}
    for r, c in enumerate(y_true):
        Y[r, idx[c]] = 1.0
    return float(np.mean(np.sum((P - Y) ** 2, axis=1)))


def expected_calibration_error(y_true: np.ndarray, P: np.ndarray, n_bins: int = 10) -> float:
    """ECE on the top-1 confidence (reliability of the predicted class)."""
    P = _as_proba(P)
    conf = P.max(axis=1)
    pred = np.asarray(CLASSES)[np.argmax(P, axis=1)]
    correct = (pred == np.asarray(y_true)).astype(float)
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece, n = 0.0, len(y_true)
    for i in range(n_bins):
        lo, hi = bins[i], bins[i + 1]
        m = (conf > lo) & (conf <= hi) if i else (conf >= lo) & (conf <= hi)
        if m.sum():
            ece += (m.sum() / n) * abs(correct[m].mean() - conf[m].mean())
    return float(ece)


def all_metrics(y_true: np.ndarray, P: np.ndarray) -> dict:
    return {
        "n": len(y_true),
        "accuracy": round(accuracy(y_true, P), 4),
        "macro_f1": round(macro_f1(y_true, P), 4),
        "log_loss": round(log_loss_(y_true, P), 4),
        "brier": round(brier_multiclass(y_true, P), 4),
        "ece": round(expected_calibration_error(y_true, P), 4),
    }


def bootstrap_ci(
    y_true: np.ndarray, P: np.ndarray, metric: str = "macro_f1",
    n_boot: int = 1000, seed: int = C.SEED, alpha: float = 0.05,
) -> dict:
    """Percentile bootstrap CI for one metric by resampling test rows."""
    fn = {"macro_f1": macro_f1, "log_loss": log_loss_, "accuracy": accuracy,
          "brier": brier_multiclass}[metric]
    y_true = np.asarray(y_true)
    P = np.asarray(P)
    rng = np.random.default_rng(seed)
    n = len(y_true)
    vals = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        vals[b] = fn(y_true[idx], P[idx])
    lo, hi = np.percentile(vals, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {"metric": metric, "point": round(float(fn(y_true, P)), 4),
            "lo": round(float(lo), 4), "hi": round(float(hi), 4), "n_boot": n_boot}
