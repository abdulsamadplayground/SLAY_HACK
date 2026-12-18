# FixFirst

Hackathon entry (SLAY HACKS 2026, Devpost). A user records an audio clip and uploads photos of a faulty everyday device (washing machine, car warning lights/noises/leaks, cordless drill/power tool; other kitchen appliances at lower confidence). An open-model pipeline extracts evidence, applies deterministic safety gates before and after the LLM, returns a ranked diagnosis with honest confidence and cited evidence, builds an interactive explanation (photo overlay, exploded diagram, three.js viewer), suggests safe next steps, and hands a diagnosis passport to nearby technicians (seeded demo data, labelled fake).

## Status

Setup/skeleton only. No application code yet. Priorities and per-feature goals live in `.kiro/specs/*/goal.md`.

## Architecture (planned)

`apps/web` (Next.js mobile-first PWA) -> `services/api` (FastAPI pipeline: capture quality checks -> device identification via label OCR -> pre-LLM safety gate -> evidence extraction (audio descriptors, vision findings, symptom answers) -> retrieval over `kb/` (pgvector) -> diagnosis engine (strict JSON schema, "I can't tell" allowed) -> post-LLM safety gate -> explanation builder -> next steps -> technician matching -> outcome loop) -> Supabase (Postgres, auth, storage, pgvector).

## Setup (this machine)

Requires: uv (present), git (present). Node.js is not yet installed; install it before web work and before enabling the Playwright MCP server.

```
make setup    # creates .venv (Python 3.12) via uv
cp .env.example .env   # fill placeholders; never commit .env
make dev      # once code exists
make test / make lint / make eval / make pre-commit / make update-docs
```

## Models used

None adopted yet. Candidates (audio feasibility spec): YAMNet, PANNs, AST, CLAP; OCR: PaddleOCR or Tesseract; LLM: open model via Ollama with optional hosted fallback. Every adoption must be recorded in `ATTRIBUTIONS.md` (licence-check skill) with licence copies under `LICENSES/` where required.

## Evaluation

First-class deliverable: top-1/top-3 accuracy per category, safety-gate recall, calibration, baseline vs plain chatbot, photo/audio/both ablation, honest failure analysis; outputs under `eval/results/` via `make eval`.

## Safety

Deterministic gates (code, unit-tested) run before and after the LLM. Exactly three verdicts: Safe to try / Check before proceeding / Do not DIY. Hard stops (mains electricity, gas, brakes, steering, airbags, fuel, hybrid/EV high voltage, swollen batteries, fire/smoke) never receive repair steps. See `.kiro/steering/safety.md`.

## Privacy

Consent before recording; EXIF stripped at ingest; retention limits (7 days demo / 30 days default); coarse location only until a technician match is accepted; photo/manual text treated as untrusted input.

## Demo access (to be filled at deployment)

- user: `TO_ADD`
- technician: `TO_ADD`
- admin: `TO_ADD`

Note: all technician records in the demo are seeded and labelled as fake.

## Licences

See `ATTRIBUTIONS.md` for the running table of models, datasets and 3D assets with sources and licences.

## Tooling for agents

Steering in `.kiro/steering/` (always: product, tech, structure, safety, security-privacy; file-match: testing, ml-guidelines, ui-guidelines; manual: workflow). Skills in `.kiro/skills/`. Save-time hooks in `.kiro/hooks/`. MCP config template at `docs/mcp-workspace-config.template.json` (copy to `.kiro/settings/mcp.json`).
