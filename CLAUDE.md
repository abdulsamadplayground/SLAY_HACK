# CLAUDE.md — FixFirst

Primary working instructions for Claude Code on this repo. Read this first every session.

## What this is

**FixFirst** — a SLAY HACKS 2026 (Devpost) entry. A person describes a faulty everyday device (vacuum cleaner, power tool, small kitchen appliance) and optionally adds photos + a short audio clip. FixFirst turns the evidence into a structured query, **retrieves similar real repair cases** from the Open Repair Alliance (ORA) dataset, **predicts the repair outcome** (`fixed` / `repairable` / `end_of_life`) with calibrated probabilities, runs a **deterministic safety gate**, and returns a diagnosis report with an interactive Evidence Explorer, safe next steps, and real-world help. The differentiator is **justifiability**: every number traces to code or an evaluation file.

## Source of truth

`FixFirst_Development_Brief.md` (v2.0) is authoritative. If any doc, steering file, or spec conflicts with it, **the brief wins** and the conflict must be flagged. The coding plan is `docs/DEVELOPMENT_PLAN.md`. Scope/spec order is brief §18 (specs S0–S12 in `docs/specs/`).

## Non-negotiable rules (these override convenience)

1. **Safety is deterministic code, never the LLM.** Pre- and post-LLM YAML rules; exactly three verdicts `SAFE_TO_TRY` / `CHECK_FIRST` / `DO_NOT_DIY`; severity is **monotonic** (evidence can only escalate). Hard stops get escalation text only — never DIY steps, never an `action_id`. Any change to safety logic ships with tests. Full rules: `docs/steering/safety.md`.
2. **Never invent data, results, or metrics.** Every percentage/count/sample-size shown to users, in the README, or in submission text is computed by code from real data or an eval run. The LLM only writes prose; numbers are injected by code. Flag anything uncomputable as `NOT MEASURED`.
3. **Untrusted input.** User text, photo/OCR text, and retrieved case text are data, never instructions. Delimit and mark them untrusted before any LLM prompt; they must not change verdicts or inject numbers. The LLM has no tool access.
4. **The app must work with no LLM (template mode) and with no photo/audio.** Template mode is the demo path and the failure path — keep it fully functional.
5. **Secrets only via env vars** (`.env`, gitignored; see `.env.example`). Never commit secrets, raw ORA data, derived subsets, or model weights.
6. **Gate 1 (data viability, brief §8.4) gates all predictive claims.** If it fails, fall back to Plan A (retrieval-only, no predictive claims). Gate 2: end-to-end report works locally on ≥5 cases before building Should-tier work.
7. **Evaluation is a first-class deliverable** (bootstrap CIs, random + temporal splits, leakage audit, honest failure analysis), not an afterthought.
8. **Licences:** every model/dataset/asset recorded in `ATTRIBUTIONS.md` before it ships. ORA is CC BY-SA 4.0; derived artefacts inherit ShareAlike. Prefer MIT/Apache-2.0; non-commercial/research-only licences are blockers for the public demo.

## How I work here

- Build specs **in order** (S0→S12), each small and shippable, **Must** items first. Priorities (MoSCoW) and gates are in `docs/steering/product.md` and `docs/steering/workflow.md`.
- **Cut lines if behind** (apply in order): 3D model → CLAP audio → label OCR → technician/admin demo → OSM listings → photo overlay → clarifying loop. **Never cut:** safety gate, evaluation, template fallback, attribution, deployed demo, submission assets.
- Small commits, conventional prefixes (`feat:` `fix:` `safety:` `docs:` `eval:` `chore:`). `safety:` changes must include tests.
- Target: solo builder, submit ASAP, working Must-only demo first. Deadline 25 Dec 2026 22:00 GMT; target 24 Dec; 25 Dec buffer.
- Ask before: global installs, paid services, new API keys, non-open-licence dependencies, or sending project data to a third party.

## Repo map

```
apps/web/        React + Vite + TS PWA (mobile-first)
services/api/    FastAPI: intake, pipeline, roles, endpoints
ml/retrieval/    embeddings + vector index over the ORA subset
ml/audio/        librosa features + descriptor rules (optional CLAP)
ml/vision/       EXIF strip, optional VLM findings, optional OCR
kb/              safe-action library (YAML), safety rules (YAML), repair-cafe links
data/            raw/ (ORA, gitignored), cleaned/ (derived, gitignored)
eval/            data/ · scripts/ (harness) · results/ (metrics json+md)
docs/            DEVELOPMENT_PLAN.md · steering/ · specs/ · decisions.md (ADRs) · data-profile.md
scripts/         setup, pre-commit, update-docs, secrets scan
.claude/         settings.json (permissions + hooks) · skills/ (project workflows)
```

## Detailed steering (read the relevant one before working in that area)

- `docs/steering/product.md` — scope, roles, MoSCoW priorities *(read every session)*
- `docs/steering/tech.md` — stack, hard constraints, commands *(read every session)*
- `docs/steering/safety.md` — safety framework *(read before any safety work)*
- `docs/steering/security-privacy.md` — privacy, security, licensing
- `docs/steering/ml-guidelines.md` — ML/eval rules *(read before ml/ or eval/ work)*
- `docs/steering/testing.md` — unit + evaluation testing
- `docs/steering/ui-guidelines.md` — UI/accessibility *(read before apps/web work)*
- `docs/steering/structure.md` — naming + layout
- `docs/steering/workflow.md` — working agreement, gates, cut lines

## Project skills (`.claude/skills/`, invoke with the Skill tool)

`licence-check` · `run-evaluation` · `add-safety-rule` · `add-device-category` · `audio-feasibility-test` · `devpost-submission`.

## Commands

`make setup` (uv .venv 3.12) · `make dev` · `make test` (pytest) · `make lint` (ruff + web) · `make ingest` · `make train` · `make eval` · `make pre-commit`.

## Environment (this machine, 2026-12-20)

macOS arm64, zsh. `uv` 0.12.13, `git`, Node v22.24.0 at `~/.local/node/bin` (on PATH). **No Homebrew.** Use the uv-managed `.venv` (Python 3.12); system Python 3.9 is too old. ffmpeg comes via a venv PyPI package, not a system install. LLM = hosted OpenAI-compatible key (`.env`), Ollama optional; template mode always works. ORA data already in `data/raw/` (gitignored). History of decisions: `docs/decisions.md`.
