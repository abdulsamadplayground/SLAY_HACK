---
inclusion: fileMatch
fileMatchPattern: ["**/tests/**", "**/test_*.py", "**/*_test.py", "**/*.test.ts", "**/*.test.tsx", "**/*.spec.ts", "**/*.spec.tsx", "services/**/*.py", "ml/**/*.py", "eval/**/*.py", "apps/web/**"]
---

# FixFirst - testing steering

- Unit tests (pytest; vitest for web) are required for: safety gates (every rule, hard-stop precedence, verdict values), diagnosis JSON-schema validation, retrieval ranking, role permissions/RLS behaviour, OCR ingestion sanitation, and retention/deletion jobs. Aim to cover every bug fix with a regression test.
- Evaluation (`eval/`) is separate from unit tests: golden diagnosis sets with top-1/top-3 accuracy, safety-gate recall on a red-flag corpus, calibration (confidence vs correctness), baseline-vs-chatbot comparison, photo/audio/both ablation, and honest failure analysis. Results are committed as tables in `eval/results/`.
- Run: `make test` (unit), `make eval` (evaluation suite). Both must pass before a submission-ready commit.
- Deterministic where possible: fixed seeds for any sampling; retrieval and gate tests must not depend on network or model availability (use fixtures/mocks).
