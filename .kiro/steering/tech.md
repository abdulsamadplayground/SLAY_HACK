---
inclusion: always
---

# FixFirst - technology steering

## Stack (working choices; record changes in docs/decisions.md)

| Layer | Choice | Notes |
|---|---|---|
| Web | React / Next.js, mobile-first PWA | `apps/web` |
| API / AI pipeline | FastAPI (Python 3.12 via uv) | `services/api` |
| DB / auth / storage / retrieval | Supabase (Postgres + pgvector) | local Postgres fallback via docker compose |
| Audio | librosa or torchaudio + audio tagger (YAMNet / PANNs / AST / CLAP - pick after the feasibility spec) | `ml/audio` |
| Vision | OpenCV + PaddleOCR or Tesseract; open vision-language model | `ml/vision` |
| LLM | open LLM via Ollama locally; optional free hosted inference fallback via `LLM_API_KEY` | strict JSON schema outputs |
| Maps | Leaflet + OpenStreetMap tiles (no API key) | |
| 3D | three.js / react-three-fiber, glTF assets | |
| Hosting | Vercel (web) + a Python host (API) for the public demo | |

Rationale and any change must get one line in `docs/decisions.md`.

## Local runtimes on this machine (audit 2026-12-17)

macOS arm64, zsh. Present: uv/uvx 0.12.13, git 2.50.1, system Python 3.9 (too old; use `uv python`/`.venv`), Docker CLI (daemon not running). Missing: Node/npm (required for web dev and the Playwright MCP). Commands below guard on availability.

## Commands (repo root)

- `make setup` - create `.venv` (Python 3.12 via uv), install API deps; later also npm install for web
- `make dev` - run API (and web, once it exists)
- `make test` - pytest unit tests
- `make lint` - ruff (python) + eslint/prettier (web, once present)
- `make eval` - run the evaluation suite into `eval/results/`

## Model strategy and fallbacks

1. Local Ollama (`OLLAMA_BASE_URL`) is the primary LLM path.
2. Hosted inference fallback only if `LLM_API_KEY` is set; log which path served each request.
3. If audio tagging proves weak in the feasibility spec, drop to photo + symptom questions as the core path and keep audio as optional enrichment.

## Conventions

- API: REST under `/api/v1`, JSON only, Pydantic-validated request/response models; diagnosis responses validated against the strict diagnosis JSON schema before leaving the service.
- Errors: `{ "error": { "code", "message" } }`; never leak stack traces to clients.
- Model artefacts live outside git (`weights/`, git-ignored); code references pinned model IDs + versions recorded in ATTRIBUTIONS.md.
