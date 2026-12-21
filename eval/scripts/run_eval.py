"""FixFirst evaluation harness (S3): reproducible metrics for the outcome models.

Run:  python -m eval.scripts.run_eval   (or `make eval`)

Reuses the single S2 training path (``ml.train.train_matrix``) so eval and train
never diverge, then computes — on BOTH the random and temporal splits, for M1/M2/M3
and the majority baseline — accuracy, macro-F1, log loss, Brier, ECE, each with a
seeded bootstrap CI; the leakage WITH/WITHOUT-masking delta; abstention coverage;
and an honest per-class failure analysis. Writes ``eval/results/metrics.json`` and
``eval/results/summary.md`` (consumed by the app / README). Deterministic: seed is
``config.SEED``; nothing is invented, every number comes from this run.
"""
from __future__ import annotations

import datetime as dt
import json

import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix

from ml import config as C
from ml import metrics as M
from ml.train import (
    build_embeddings,
    gate1_item4,
    leakage_delta,
    select_production,
    train_matrix,
)

RESULTS = C.REPO / "eval" / "results"
OUTCOMES = list(C.OUTCOMES)
N_BOOT = 500
BOOT_METRICS = ("macro_f1", "log_loss")


def _model_block(y, P) -> dict:
    block = M.all_metrics(y, P)
    block["ci"] = {m: M.bootstrap_ci(y, P, metric=m, n_boot=N_BOOT) for m in BOOT_METRICS}
    return block


def abstention_report(df, emb_raw, prod_probs, test_rows, thr, k=C.RETRIEVE_K) -> dict:
    """Abstention coverage on the production (random) test split, using the same
    rule as serving: top similarity (within the device category for deep/optional
    categories, else whole corpus), candidate count, and top calibrated prob."""
    E = emb_raw
    cats = df["fixfirst_category"].to_numpy()
    y = df["outcome"].to_numpy()
    deep = set(C.DEEP_CATEGORIES + C.OPTIONAL_CATEGORIES)

    # candidate-pool sizes per category (for n_similar)
    cat_counts = pd.Series(cats).value_counts().to_dict()

    pred = np.asarray(OUTCOMES)[prod_probs.argmax(1)]
    top_prob = prod_probs.max(1)

    n = len(test_rows)
    abstain = np.zeros(n, dtype=bool)
    for start in range(0, n, 256):
        rows = test_rows[start:start + 256]
        sims = E[rows] @ E.T  # (chunk, corpus)
        for j, row in enumerate(rows):
            cat = cats[row]
            if cat in deep:
                pool = cats == cat
                n_cand = cat_counts[cat] - 1
            else:
                pool = np.ones(len(cats), dtype=bool)
                n_cand = len(cats) - 1
            s = sims[j].copy()
            s[row] = -np.inf           # exclude self
            s[~pool] = -np.inf
            top_sim = float(s.max())
            n_similar = min(k, max(n_cand, 0))
            gj = start + j
            abstain[gj] = (
                n_similar < thr["min_similar"]
                or top_sim < thr["min_similarity"]
                or top_prob[gj] < thr["min_top_prob"]
            )

    yt = y[test_rows]
    answered = ~abstain
    return {
        "n_test": int(n),
        "n_abstained": int(abstain.sum()),
        "coverage": round(float(answered.mean()), 4),
        "accuracy_overall": round(float((pred == yt).mean()), 4),
        "accuracy_on_answered": round(float((pred[answered] == yt[answered]).mean()), 4)
        if answered.any() else None,
        "thresholds": thr,
    }


def failure_analysis(y, P) -> dict:
    pred = np.asarray(OUTCOMES)[P.argmax(1)]
    cm = confusion_matrix(y, pred, labels=OUTCOMES)
    rep = classification_report(y, pred, labels=OUTCOMES, output_dict=True, zero_division=0)
    # largest off-diagonal confusion
    worst = {"true": None, "pred": None, "count": 0}
    for i, ti in enumerate(OUTCOMES):
        for j, pj in enumerate(OUTCOMES):
            if i != j and cm[i, j] > worst["count"]:
                worst = {"true": ti, "pred": pj, "count": int(cm[i, j])}
    per_class = {c: {"precision": round(rep[c]["precision"], 4),
                     "recall": round(rep[c]["recall"], 4),
                     "f1": round(rep[c]["f1-score"], 4),
                     "support": int(rep[c]["support"])} for c in OUTCOMES}
    return {
        "confusion_matrix": {"labels": OUTCOMES, "rows_true_cols_pred": cm.tolist()},
        "per_class": per_class,
        "most_confused": worst,
    }


def run() -> dict:
    df = pd.read_parquet(C.CLEANED_PARQUET)
    emb = build_embeddings(df)                 # cached from training
    results = train_matrix(df, emb)
    production = select_production(results)
    prod_split, prod_mask, prod_kind = production

    metrics_by_split: dict = {}
    for (split_name, mask), r in results.items():
        y = r["y_test"]
        block = metrics_by_split.setdefault(split_name, {}).setdefault(
            "masked" if mask else "raw", {})
        for name, P in r["test_probs"].items():
            block[name] = _model_block(y, P)
        block["_sizes"] = r["sizes"]

    gate = gate1_item4(results, production)
    gate["leakage_delta"] = leakage_delta(results, prod_kind)

    # abstention + failure analysis on the production (random/masked) model & split
    prod_r = results[(prod_split, prod_mask)]
    prod_P = prod_r["test_probs"][prod_kind]
    absr = abstention_report(df, emb[False], prod_P, prod_r["test_rows"],
                             thr={"min_similar": C.ABSTAIN_MIN_SIMILAR,
                                  "min_similarity": C.ABSTAIN_MIN_SIMILARITY,
                                  "min_top_prob": C.ABSTAIN_MIN_TOP_PROB})
    fail = {s: failure_analysis(results[(s, prod_mask)]["y_test"],
                                results[(s, prod_mask)]["test_probs"][prod_kind])
            for s in ("random", "temporal")}

    calib = {k: results[(prod_split, prod_mask)]["models"][k].calibration for k in C.MODEL_IDS}

    out = {
        "meta": {
            "generated": dt.datetime.now().isoformat(timespec="seconds"),
            "data_version": C.DATA_VERSION,
            "n_cases": len(df),
            "seed": C.SEED,
            "embedding_model": C.EMB_MODEL_ID,
            "production_model": prod_kind,
            "production_regime": "leakage-masked" if prod_mask else "raw",
            "calibration_method": calib,
            "n_boot": N_BOOT,
        },
        "gate1_item4": gate,
        "metrics": metrics_by_split,
        "abstention": absr,
        "failure_analysis": fail,
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "metrics.json").write_text(json.dumps(out, indent=2))
    (RESULTS / "summary.md").write_text(render_summary(out))
    return out


def render_summary(out: dict) -> str:
    m = out["meta"]
    g = out["gate1_item4"]
    lines = [
        "# FixFirst — evaluation summary (S3)",
        "",
        (f"_Generated by `make eval` on {m['generated']}. Source: {m['data_version']} "
         f"({m['n_cases']:,} cases), seed {m['seed']}. Do not hand-edit._"),
        "",
        (f"Embedding model: `{m['embedding_model']}`. Production model: "
         f"**{m['production_model']}** ({m['production_regime']}, "
         f"calibration={m['calibration_method'][m['production_model']]}). "
         f"Bootstrap CIs: {m['n_boot']} resamples."),
        "",
        "## Gate 1 item 4 — classifier beats majority baseline",
        "",
        (f"**Verdict (primary = random split): {'✅ PASS' if g['pass'] else '❌ FAIL'}** "
         "(must beat baseline on BOTH log loss AND macro-F1)."),
        "",
        "| split | model log loss | baseline log loss | model macro-F1 | baseline macro-F1 | pass |",
        "|---|---|---|---|---|---|",
    ]
    for s, v in g["per_split"].items():
        lines.append(
            f"| {s} | {v['model_log_loss']} | {v['baseline_log_loss']} | "
            f"{v['model_macro_f1']} | {v['baseline_macro_f1']} | "
            f"{'✅' if v['pass'] else '❌'} |")

    lines += ["", "## Model comparison (test set)", ""]
    for split_name, regimes in out["metrics"].items():
        lines += [f"### {split_name} split", "",
                  "| regime | model | acc | macro-F1 (95% CI) | log loss (95% CI) | Brier | ECE |",
                  "|---|---|---|---|---|---|---|"]
        for regime in ("raw", "masked"):
            for name in list(C.MODEL_IDS) + ["baseline"]:
                b = regimes[regime][name]
                f1, ll = b["ci"]["macro_f1"], b["ci"]["log_loss"]
                lines.append(
                    f"| {regime} | {name} | {b['accuracy']} | "
                    f"{b['macro_f1']} [{f1['lo']}, {f1['hi']}] | "
                    f"{b['log_loss']} [{ll['lo']}, {ll['hi']}] | {b['brier']} | {b['ece']} |")
        lines.append("")

    lines += ["## Leakage audit — WITH vs WITHOUT masking", "",
              f"Production model `{m['production_model']}`, metric delta (masked − raw):", "",
              "| split | macro-F1 raw | macro-F1 masked | Δ macro-F1 | log loss raw | log loss masked | Δ log loss |",
              "|---|---|---|---|---|---|---|"]
    for s, v in g["leakage_delta"].items():
        lines.append(
            f"| {s} | {v['raw']['macro_f1']} | {v['masked']['macro_f1']} | "
            f"{v['delta_macro_f1_masked_minus_raw']:+} | {v['raw']['log_loss']} | "
            f"{v['masked']['log_loss']} | {v['delta_log_loss_masked_minus_raw']:+} |")
    lines += ["",
              ("A drop in masked performance is the honest cost of removing outcome-describing "
               "phrases (e.g. \"replaced\", \"beyond repair\") that leak the label. The production "
               "model is the masked variant."), ""]

    a = out["abstention"]
    lines += ["## Abstention coverage (production model, random test split)", "",
              (f"- Coverage (answered): **{a['coverage']:.1%}** "
               f"({a['n_test'] - a['n_abstained']:,}/{a['n_test']:,}); "
               f"abstained {a['n_abstained']:,}."),
              (f"- Accuracy overall: {a['accuracy_overall']:.1%}; "
               "accuracy on answered: "
               + (f"{a['accuracy_on_answered']:.1%}." if a['accuracy_on_answered'] is not None else "n/a.")),
              (f"- Thresholds: ≥{a['thresholds']['min_similar']} similar, similarity "
               f"≥{a['thresholds']['min_similarity']}, top prob ≥{a['thresholds']['min_top_prob']}."),
              ""]

    lines += ["## Failure analysis (production model)", ""]
    for s, fa in out["failure_analysis"].items():
        w = fa["most_confused"]
        lines += [f"### {s} split", "",
                  (f"Most-confused: true **{w['true']}** predicted **{w['pred']}** "
                   f"({w['count']} cases)."), "",
                  "| class | precision | recall | f1 | support |", "|---|---|---|---|---|"]
        for c, pc in fa["per_class"].items():
            lines.append(f"| {c} | {pc['precision']} | {pc['recall']} | {pc['f1']} | {pc['support']:,} |")
        cm = fa["confusion_matrix"]
        lines += ["", "Confusion (rows=true, cols=pred): " + ", ".join(cm["labels"]), "",
                  "| true\\pred | " + " | ".join(cm["labels"]) + " |",
                  "|---" * (len(cm["labels"]) + 1) + "|"]
        for lbl, rowv in zip(cm["labels"], cm["rows_true_cols_pred"]):
            lines.append(f"| {lbl} | " + " | ".join(str(x) for x in rowv) + " |")
        lines.append("")

    return "\n".join(lines)


def main() -> None:
    out = run()
    g = out["gate1_item4"]
    print(f"eval complete -> {RESULTS/'metrics.json'} + summary.md")
    print(f"Gate 1 item 4: {'PASS' if g['pass'] else 'FAIL'} (production={out['meta']['production_model']})")


if __name__ == "__main__":
    main()
