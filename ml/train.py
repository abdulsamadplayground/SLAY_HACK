"""S2 training orchestrator: build index, train/calibrate M1/M2/M3, record Gate 1.

Run:  python -m ml.train   (or `make train`)

Pipeline (deterministic, seed = config.SEED):
  1. Embed the corpus (raw + leakage-masked variants; cached).
  2. Build + save the retrieval index (raw embeddings).
  3. For each split (random, temporal) × mask variant (raw, masked) × model
     (M1/M2/M3): fit on train, calibrate on val, score test. Plus the majority
     baseline. One training path is shared with the S3 eval harness.
  4. Select the production model by validation log loss (among masked variants —
     leakage-masked is the honest serving choice, ADR-10/ADR-12).
  5. Save the production bundle to weights/ and record the Gate 1 item-4 verdict
     (model vs baseline on BOTH log loss AND macro-F1) to eval/results/.

No numbers are invented: every metric comes from this run on the real data.
"""
from __future__ import annotations

import json
import pickle
from dataclasses import replace

import numpy as np
import pandas as pd

from . import config as C
from . import embed as _embed
from . import metrics as M
from . import models as Mod
from . import text as T
from .retrieval.index import RetrievalIndex
from .splits import get_split

SPLITS = ("random", "temporal")
MASKS = (False, True)  # raw, masked
GATE1_JSON = C.REPO / "eval" / "results" / "gate1_item4.json"


# --------------------------------------------------------------------------- #
# embeddings + index
# --------------------------------------------------------------------------- #
def build_embeddings(df: pd.DataFrame) -> dict[bool, np.ndarray]:
    out = {}
    for mask in MASKS:
        tag = "masked" if mask else "raw"
        texts = T.prepare_text(df, mask).tolist()
        out[mask] = _embed.embed_corpus(texts, tag=tag)
    return out


def build_index(df: pd.DataFrame, emb_raw: np.ndarray) -> RetrievalIndex:
    idx = RetrievalIndex.build(df, emb_raw)
    idx.save()
    return idx


# --------------------------------------------------------------------------- #
# training matrix (shared with S3)
# --------------------------------------------------------------------------- #
def _features(kind: str, df: pd.DataFrame, emb: dict[bool, np.ndarray], mask: bool, rows: np.ndarray):
    if Mod.FEATURE[kind] == "text":
        return T.prepare_text(df, mask).to_numpy()[rows].tolist()
    return emb[mask][rows]


def train_variant(df: pd.DataFrame, emb: dict, split_name: str, mask: bool) -> dict:
    sp = get_split(df, split_name)
    y = df["outcome"].to_numpy()
    y_tr, y_val, y_test = y[sp.train], y[sp.val], y[sp.test]

    models: dict[str, Mod.OutcomeModel] = {}
    test_probs: dict[str, np.ndarray] = {}
    val_logloss: dict[str, float] = {}

    for kind in C.MODEL_IDS:
        X_tr = _features(kind, df, emb, mask, sp.train)
        X_val = _features(kind, df, emb, mask, sp.val)
        X_test = _features(kind, df, emb, mask, sp.test)
        m, sel_ll = Mod.fit_calibrate(kind, X_tr, y_tr, X_val, y_val)
        m = replace(m, masked=mask)
        models[kind] = m
        test_probs[kind] = m.predict_proba(X_test)
        val_logloss[kind] = sel_ll  # honest held-out selection score

    base = Mod.MajorityBaseline().fit(y_tr)
    test_probs["baseline"] = base.predict_proba(len(y_test))

    return {
        "split": split_name,
        "mask": mask,
        "sizes": sp.sizes(),
        "test_rows": sp.test,
        "y_test": y_test,
        "y_val": y_val,
        "test_probs": test_probs,
        "val_logloss": val_logloss,
        "models": models,
    }


def train_matrix(df: pd.DataFrame, emb: dict) -> dict:
    results = {}
    for split_name in SPLITS:
        for mask in MASKS:
            results[(split_name, mask)] = train_variant(df, emb, split_name, mask)
    return results


# --------------------------------------------------------------------------- #
# selection + Gate 1
# --------------------------------------------------------------------------- #
def select_production(results: dict) -> tuple[str, bool, str]:
    """Pick (split, mask, kind). Serving uses the random split; masked variants
    only (leakage-masked is the honest choice); best validation log loss wins."""
    split_name = "random"
    mask = True
    vl = results[(split_name, mask)]["val_logloss"]
    kind = min(vl, key=vl.get)
    return split_name, mask, kind


def gate1_item4(results: dict, production: tuple[str, bool, str]) -> dict:
    """Model vs majority baseline on BOTH log loss AND macro-F1, per split.
    Verdict is on the production (masked) model; raw shown for honesty."""
    _, _, kind = production
    per_split = {}
    overall_pass = True
    for split_name in SPLITS:
        r = results[(split_name, True)]  # masked = production regime
        y = r["y_test"]
        Pm = r["test_probs"][kind]
        Pb = r["test_probs"]["baseline"]
        model_ll, base_ll = M.log_loss_(y, Pm), M.log_loss_(y, Pb)
        model_f1, base_f1 = M.macro_f1(y, Pm), M.macro_f1(y, Pb)
        beats_ll = model_ll < base_ll
        beats_f1 = model_f1 > base_f1
        passed = bool(beats_ll and beats_f1)
        overall_pass = overall_pass and (passed if split_name == "random" else True)
        per_split[split_name] = {
            "model_log_loss": round(model_ll, 4), "baseline_log_loss": round(base_ll, 4),
            "model_macro_f1": round(model_f1, 4), "baseline_macro_f1": round(base_f1, 4),
            "beats_log_loss": beats_ll, "beats_macro_f1": beats_f1, "pass": passed,
        }
    return {
        "production_model": kind, "regime": "leakage-masked",
        "primary_split": "random",
        "pass": overall_pass, "per_split": per_split,
    }


def leakage_delta(results: dict, kind: str) -> dict:
    """Metric delta WITH vs WITHOUT masking the leakage phrases (S2 item 4)."""
    out = {}
    for split_name in SPLITS:
        raw = results[(split_name, False)]
        msk = results[(split_name, True)]
        yr, ym = raw["y_test"], msk["y_test"]
        mr, mm = M.all_metrics(yr, raw["test_probs"][kind]), M.all_metrics(ym, msk["test_probs"][kind])
        out[split_name] = {
            "raw": {"macro_f1": mr["macro_f1"], "log_loss": mr["log_loss"], "accuracy": mr["accuracy"]},
            "masked": {"macro_f1": mm["macro_f1"], "log_loss": mm["log_loss"], "accuracy": mm["accuracy"]},
            "delta_macro_f1_masked_minus_raw": round(mm["macro_f1"] - mr["macro_f1"], 4),
            "delta_log_loss_masked_minus_raw": round(mm["log_loss"] - mr["log_loss"], 4),
        }
    return out


# --------------------------------------------------------------------------- #
# production bundle
# --------------------------------------------------------------------------- #
def save_production_bundle(results: dict, production: tuple[str, bool, str]) -> dict:
    split_name, mask, kind = production
    model = results[(split_name, mask)]["models"][kind]
    C.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    with open(C.MODELS_DIR / "production.pkl", "wb") as f:
        pickle.dump(model, f)
    manifest = {
        "model_id": kind, "masked": mask, "selection_split": split_name,
        "embedding_model": C.EMB_MODEL_ID, "data_version": C.DATA_VERSION,
        "classes": list(C.OUTCOMES), "feature": Mod.FEATURE[kind],
        "abstain": {
            "min_similar": C.ABSTAIN_MIN_SIMILAR,
            "min_similarity": C.ABSTAIN_MIN_SIMILARITY,
            "min_top_prob": C.ABSTAIN_MIN_TOP_PROB,
        },
    }
    (C.MODELS_DIR / "production_manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def main() -> None:
    df = pd.read_parquet(C.CLEANED_PARQUET)
    print(f"cases: {len(df):,}")

    print("embedding corpus (raw + masked)...")
    emb = build_embeddings(df)
    print("building retrieval index...")
    build_index(df, emb[False])

    print("training M1/M2/M3 across splits × mask variants...")
    results = train_matrix(df, emb)

    production = select_production(results)
    manifest = save_production_bundle(results, production)
    gate = gate1_item4(results, production)
    gate["leakage_delta"] = leakage_delta(results, production[2])

    GATE1_JSON.parent.mkdir(parents=True, exist_ok=True)
    GATE1_JSON.write_text(json.dumps(gate, indent=2))

    print(f"\nproduction model: {manifest['model_id']} (masked={manifest['masked']})")
    print(f"Gate 1 item 4 (random split): {'PASS' if gate['pass'] else 'FAIL'}")
    for s, v in gate["per_split"].items():
        print(f"  [{s}] model log_loss={v['model_log_loss']} vs base {v['baseline_log_loss']} | "
              f"model macro-F1={v['model_macro_f1']} vs base {v['baseline_macro_f1']} "
              f"-> {'pass' if v['pass'] else 'FAIL'}")
    print(f"gate verdict -> {GATE1_JSON}")


if __name__ == "__main__":
    main()
