---
inclusion: always
---

# FixFirst - repository structure and naming

```
apps/web/        Next.js PWA (user, technician and admin UIs)
services/api/    FastAPI service: pipeline orchestration, roles, endpoints
ml/audio/        audio descriptors and tagging candidates
ml/vision/       photo evidence extraction, OCR, vision-language calls
ml/retrieval/    knowledge-base embedding + pgvector retrieval
kb/              curated knowledge-base sources, per-device files, licences
eval/            data/ (test sets), scripts/, results/ (metrics tables)
docs/            decisions.md (ADRs), templates, submission material
scripts/         setup, pre-commit, update-docs, secrets scan
LICENSES/        copies of licences for bundled assets when required
```

Naming: kebab-case folders; Python `snake_case` modules (`device_identification.py`); React `PascalCase` components; tests mirrored as `test_<module>.py` (pytest) and `*.test.tsx` (vitest/playwright). Safety-gate code lives in importable paths containing `safety` so the save-time safety hook can match it (e.g. `services/api/safety/gates.py`, tests `tests/test_safety_gates.py`).

Specs live in `.kiro/specs/<feature>/` (requirements.md, design.md, tasks.md once a spec starts; `goal.md` holds the seeded goal paragraph).
