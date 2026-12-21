"""Outcome models M1/M2/M3 with probability calibration (S2).

* **M1** TF-IDF (1–2 grams) + multinomial LogisticRegression — text in.
* **M2** sentence-embedding + LogisticRegression — embedding vectors in.
* **M3** cosine kNN over embeddings — embedding vectors in.

Each base estimator is fit on the train split, then calibrated on the validation
split (isotonic, one-vs-rest) via a frozen wrapper. ``predict_proba`` always
returns columns in ``config.OUTCOMES`` order regardless of sklearn's internal
class ordering. The majority-class baseline is here too (Gate 1 item 4 compares
against it).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss as _sk_log_loss
from sklearn.model_selection import train_test_split as _tts
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline

from . import config as C

try:  # sklearn >=1.6 preferred way to calibrate a prefit model
    from sklearn.frozen import FrozenEstimator

    def _freeze(est):
        return FrozenEstimator(est)
    _CAL_KW: dict = {}
except ImportError:  # pragma: no cover - older sklearn fallback
    def _freeze(est):
        return est
    _CAL_KW = {"cv": "prefit"}

CLASSES = list(C.OUTCOMES)

# feature kind per model: "text" takes list[str]; "embedding" takes np.ndarray
FEATURE = {"m1_tfidf_lr": "text", "m2_emb_lr": "embedding", "m3_knn": "embedding"}


def _base_estimator(kind: str):
    if kind == "m1_tfidf_lr":
        return Pipeline([
            ("tfidf", TfidfVectorizer(
                ngram_range=(1, 2), min_df=5, max_features=50_000,
                sublinear_tf=True, strip_accents="unicode",
            )),
            ("lr", LogisticRegression(
                max_iter=1000, C=4.0, class_weight="balanced", n_jobs=-1,
            )),
        ])
    if kind == "m2_emb_lr":
        return LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced", n_jobs=-1)
    if kind == "m3_knn":
        return KNeighborsClassifier(n_neighbors=25, metric="cosine", weights="distance", n_jobs=-1)
    raise ValueError(f"unknown model kind: {kind!r}")


@dataclass
class OutcomeModel:
    kind: str
    estimator: object           # calibrated classifier
    classes_: np.ndarray        # estimator's own class order
    masked: bool                # trained on leakage-masked text?
    calibration: str = ""       # "isotonic" | "sigmoid" (chosen by val log loss)

    @property
    def feature(self) -> str:
        return FEATURE[self.kind]

    def predict_proba(self, X) -> np.ndarray:
        """Return calibrated probabilities in config.OUTCOMES column order."""
        P = self.estimator.predict_proba(X)
        order = [list(self.classes_).index(c) for c in CLASSES]
        return P[:, order]


def _subset(X, idx):
    return X[idx] if isinstance(X, np.ndarray) else [X[i] for i in idx]


def fit_calibrate(
    kind: str, X_tr, y_tr, X_val, y_val, method: str | None = None, seed: int = C.SEED,
) -> tuple[OutcomeModel, float]:
    """Fit base on train; choose calibration method and score the model HONESTLY.

    Isotonic calibration can overfit the calibration set, which makes a naive
    "val log loss" selection prefer whichever model overfits val hardest (kNN).
    To avoid that, validation is split (stratified) into a calibration part and a
    disjoint *selection* part: both isotonic and sigmoid calibrators are fit on the
    calibration part and scored by log loss on the selection part; the better method
    wins and its selection log loss is the returned model-selection score. The final
    production calibrator is then refit on the FULL val set with the chosen method.

    Returns ``(model, selection_log_loss)``. ``selection_log_loss`` is the honest,
    not-overfit score used by ``select_production`` (ml-guidelines §10)."""
    base = _base_estimator(kind)
    base.fit(X_tr, y_tr)

    y_val = np.asarray(y_val)
    idx = np.arange(len(y_val))
    cal_i, sel_i = _tts(idx, test_size=0.3, random_state=seed, stratify=y_val)
    Xc, Xs = _subset(X_val, cal_i), _subset(X_val, sel_i)
    yc, ys = y_val[cal_i], y_val[sel_i]

    methods = [method] if method else ["isotonic", "sigmoid"]
    best = None
    for m in methods:
        cal = CalibratedClassifierCV(_freeze(base), method=m, **_CAL_KW)
        cal.fit(Xc, yc)
        ll = _sk_log_loss(ys, cal.predict_proba(Xs), labels=list(cal.classes_))
        if best is None or ll < best[0]:
            best = (ll, m)
    sel_ll, chosen = best

    final = CalibratedClassifierCV(_freeze(base), method=chosen, **_CAL_KW)
    final.fit(X_val, y_val)
    model = OutcomeModel(kind=kind, estimator=final, classes_=final.classes_,
                         masked=False, calibration=chosen)
    return model, float(sel_ll)


class MajorityBaseline:
    """Predicts the train-set class priors for every row (Gate 1 item-4 reference)."""

    def __init__(self):
        self.priors_: np.ndarray | None = None

    def fit(self, y_tr) -> MajorityBaseline:
        y = np.asarray(y_tr)
        self.priors_ = np.array([(y == c).mean() for c in CLASSES], dtype=np.float64)
        return self

    def predict_proba(self, n: int) -> np.ndarray:
        assert self.priors_ is not None, "fit the baseline first"
        return np.tile(self.priors_, (n, 1))
