"""Unit tests for splits, leakage masking, and metrics helpers."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml import config as C
from ml import metrics as M
from ml import splits, text


def _toy_df(n: int = 300) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    dates = pd.date_range("2020-01-01", "2026-06-01", periods=n).astype(str)
    return pd.DataFrame({
        "outcome": rng.choice(list(C.OUTCOMES), size=n),
        "event_date": dates,
        "problem": ["the motor broke"] * n,
    })


def test_random_split_deterministic_and_disjoint():
    df = _toy_df()
    a = splits.random_split(df)
    b = splits.random_split(df)
    assert np.array_equal(a.test, b.test) and np.array_equal(a.train, b.train)
    allidx = set(a.train) | set(a.val) | set(a.test)
    assert allidx == set(range(len(df)))
    assert not (set(a.train) & set(a.test)) and not (set(a.val) & set(a.test))


def test_temporal_val_before_test():
    df = _toy_df()
    sp = splits.temporal_split(df)
    ed = pd.to_datetime(df["event_date"])
    assert ed.iloc[sp.val].max() < ed.iloc[sp.test].min()


def test_mask_leakage_replaces_phrases():
    masked = text.mask_leakage("I replaced the motor and it works now")
    assert "replaced" not in masked.lower()
    assert "works now" not in masked.lower()
    assert "[redacted]" in masked
    assert "motor" in masked  # non-leakage content preserved


def test_metrics_sane_bounds():
    y = np.array(["fixed", "repairable", "end_of_life", "fixed"])
    # perfect predictions
    P = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 0, 0]], dtype=float)
    m = M.all_metrics(y, P)
    assert m["accuracy"] == 1.0 and m["macro_f1"] == 1.0
    assert m["log_loss"] >= 0.0 and 0.0 <= m["ece"] <= 1.0


def test_log_loss_respects_class_column_order():
    # OUTCOMES order is (fixed, repairable, end_of_life); 'fixed' is column 0.
    y = np.array(["fixed", "fixed", "fixed"])
    good = np.array([[0.8, 0.1, 0.1]] * 3)   # high prob on the TRUE class (col 0)
    bad = np.array([[0.1, 0.1, 0.8]] * 3)    # high prob on the WRONG column
    assert abs(M.log_loss_(y, good) - (-np.log(0.8))) < 1e-6
    assert M.log_loss_(y, bad) > M.log_loss_(y, good)


def test_majority_baseline_log_loss_equals_entropy():
    # When predictions are the class priors and labels follow the same distribution,
    # cross-entropy must equal the prior entropy (catches column mis-ordering).
    from ml import models as Mod
    rng = np.random.default_rng(3)
    y = rng.choice(list(C.OUTCOMES), size=9000, p=[0.5, 0.3, 0.2])
    base = Mod.MajorityBaseline().fit(y)
    P = base.predict_proba(len(y))
    pri = base.priors_
    entropy = float(-np.sum(pri * np.log(pri)))
    assert abs(M.log_loss_(y, P) - entropy) < 0.02


def test_bootstrap_ci_brackets_point():
    rng = np.random.default_rng(1)
    y = rng.choice(list(C.OUTCOMES), size=200)
    P = rng.dirichlet(np.ones(3), size=200)
    ci = M.bootstrap_ci(y, P, metric="macro_f1", n_boot=200)
    assert ci["lo"] <= ci["point"] <= ci["hi"]
