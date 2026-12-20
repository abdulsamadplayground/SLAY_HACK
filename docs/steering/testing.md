# FixFirst - testing steering

> Kept in sync with `FixFirst_Development_Brief.md` v2.0 §16, §17.

- Unit tests (pytest; vitest for web) are required for: safety gates (every rule, hard-stop precedence, monotonic severity, the three verdict values), diagnosis JSON-schema validation and LLM-output validators, retrieval ranking and the stats computed in code, abstention thresholds, role permissions, OCR/evidence sanitation, and retention/deletion jobs. Cover every bug fix with a regression test.
- Deterministic where possible: fixed seeds for sampling; retrieval and gate tests must not depend on network or model availability (use fixtures/mocks). The template-mode path must be fully testable with no LLM.
- **Evaluation (`eval/`) is a separate first-class deliverable**, not unit tests. It computes, per brief §16.1: accuracy, macro-F1, log loss, Brier, ECE (10 bins), per-category breakdown, coverage-vs-accuracy for abstention, with **95% bootstrap CIs**, on both random and temporal splits. Models M0 (majority) → M5 (LLM + retrieved evidence). Plus retrieval quality (manual top-5 rating of 30 queries), grounding (validator pass rate + manual audit of 30 reports), safety (§10.4), and a small multimodal sanity set (≥15 audio, ≥15 photos) with explicit small-sample caveats.
- One command (`make eval`) regenerates everything into `eval/results/*.json` + a markdown summary. **Never hand-edit numbers;** flag anything uncomputable as NOT MEASURED. Include a failure-analysis doc with ≥5 concrete cases.
- `make test` (unit) and `make eval` must both pass before any submission-ready commit.
