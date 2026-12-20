---
name: run-evaluation
description: Run the FixFirst evaluation suite and produce the metrics tables (accuracy, macro-F1, log loss, Brier, calibration/ECE, baseline vs pipeline, abstention coverage, leakage audit, safety-gate recall) under eval/results/. Use when asked to evaluate the pipeline, produce eval metrics, or compare against baselines.
---

# run-evaluation

1. Ensure the eval datasets/splits exist in `eval/data/`: cleaned ORA holdout (random 15% + temporal), the safety red-flag corpus, and the small multimodal sanity set (audio/photo).
2. Run the harness in `eval/scripts/` (or `make eval`); pin seeds, cache LLM/model calls keyed by input hash, and record model ids/revisions alongside results.
3. Produce `eval/results/metrics.{json,md}` with, per brief §16.1: accuracy, macro-F1, log loss, Brier, ECE (10 bins), per-category breakdown, coverage-vs-accuracy for abstention, and **95% bootstrap CIs**, for models M0 (majority) → M5 (LLM + retrieved evidence), on random and temporal splits.
4. Include retrieval quality (manual top-5 rating of 30 queries), grounding (validator pass rate + manual audit of 30 reports), safety-gate recall + false-positive rate, and the leakage-audit effect.
5. Write `eval/results/failures.md`: ≥5 concrete failure cases, abstention frequency, and mis-calibration examples.
6. **Never edit numbers by hand;** regenerate from the harness. Flag anything uncomputable as NOT MEASURED rather than omitting it.
