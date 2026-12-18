---
name: run-evaluation
description: Run the FixFirst evaluation suite and produce the metrics tables (top-1/top-3 accuracy, safety-gate recall, calibration, baseline vs plain chatbot, photo/audio/both ablation) under eval/results/. Use when asked to evaluate the diagnosis pipeline, produce eval metrics, or compare against the chatbot baseline.
---

# run-evaluation

1. Ensure the eval datasets in `eval/data/` are present (goldens with expected causes, red-flag safety corpus, ablation splits: photo-only, audio-only, both).
2. Run the suite entrypoint in `eval/scripts/` (or `make eval`); pin seeds, cache model calls, and record model ids/versions alongside results.
3. Produce `eval/results/metrics.md` with tables: top-1/top-3 accuracy per device category, safety-gate recall and false-stop rate, calibration (stated confidence vs correctness buckets), baseline-vs-pipeline deltas, ablation deltas.
4. Write `eval/results/failures.md`: honest analysis of misses, "can't tell" frequency, and mis-calibration examples.
5. Never edit numbers by hand; regenerate from the harness. Flag any metric that cannot be computed yet as NOT MEASURED rather than omitting it silently.
