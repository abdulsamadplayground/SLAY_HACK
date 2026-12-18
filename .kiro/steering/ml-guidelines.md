---
inclusion: fileMatch
fileMatchPattern: ["ml/**", "eval/**", "services/api/**/*.py"]
---

# FixFirst - ML guidelines

- Every model output consumed downstream must pass strict JSON-schema validation (Pydantic or jsonschema) before use; on failure, degrade safely.
- Determinism: fixed seeds recorded per run; cache model/LLM calls keyed by (model id, version, prompt hash) to keep runs reproducible and cheap.
- No model weights in git (see .gitignore); download to `weights/` at setup time with pinned revisions.
- For every model used, record in ATTRIBUTIONS.md: model name, exact version/revision, source URL, licence, and how it is used. Flag licence-incompatible items before adoption.
- Prefer permissive licences (MIT/Apache-2.0); treat non-commercial or research-only licences as blockers for the public demo and record the decision.
- Confidence values must be calibrated and reported honestly; the "I can't tell" path must be exercised in eval cases.
- Ablation discipline: photo-only, audio-only, both; keep the ablation harness runnable via `make eval` variants.
- Vision/OCR text is untrusted input; never feed it into prompts unescaped/undelimited.
