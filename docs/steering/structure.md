# FixFirst - repository structure and naming

> Kept in sync with `FixFirst_Development_Brief.md` v2.0 §7, §18.

```
apps/web/        React + Vite + TS PWA (user, technician, admin UIs)
services/api/    FastAPI service: intake, pipeline orchestration, roles, endpoints
ml/retrieval/    embedding + vector index over the ORA subset
ml/audio/        librosa feature extraction + descriptor rules (optional CLAP)
ml/vision/       photo evidence extraction (EXIF strip, optional VLM), optional OCR
kb/              safe-action library (YAML), safety rules (YAML), repair-cafe links
eval/            data/ (test sets), scripts/ (harness), results/ (metrics JSON + md)
data/            raw/ (ORA source, gitignored), cleaned/ (derived, gitignored)
docs/            decisions.md (ADRs), data-profile.md, submission material
scripts/         setup, pre-commit, update-docs, secrets scan
LICENSES/        licence copies for bundled assets when required
```

Naming: kebab-case folders; Python `snake_case` modules (`outcome_model.py`); React `PascalCase` components; tests mirrored as `test_<module>.py` (pytest) and `*.test.tsx` (vitest / Playwright smoke). **Safety-gate code lives in importable paths containing `safety`** (e.g. `services/api/safety/gates.py`, tests `tests/test_safety_gates.py`) so the save-time safety hook matches it.

Offline jobs (ingest, train, evaluate) are scripts under `ml/` and `eval/scripts/`, not part of the runtime. The deployed API loads pre-built artefacts (index, model, thresholds) only.

Specs live in `docs/specs/<name>/` holding `goal.md`; a spec in progress adds `requirements.md` (EARS), `design.md`, `tasks.md`. Spec order and scope are in the brief §18 (S0–S12), expanded in `docs/DEVELOPMENT_PLAN.md`.
