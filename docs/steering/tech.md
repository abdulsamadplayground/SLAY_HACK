# FixFirst - technology steering

> Kept in sync with `FixFirst_Development_Brief.md` v2.0 §7. Record any change as a one-paragraph ADR in `docs/decisions.md`.

## Stack (working choices)

| Layer | Choice | Notes |
|---|---|---|
| Frontend | React + Vite + TypeScript + Tailwind | mobile-first PWA; charts via a lightweight lib (Recharts or similar) |
| Backend | Python 3.12 (uv), FastAPI, Pydantic | strict schemas for every LLM output |
| ML | scikit-learn, sentence-transformers, FAISS (or NumPy for small indexes), librosa | **CPU only**; deployed API must not need a GPU |
| Embeddings | `paraphrase-multilingual-MiniLM-L12-v2` (Apache-2.0, 384d) or `multilingual-e5-small` (MIT — VERIFY) | choose by validation retrieval quality + speed |
| LLM | provider abstraction over an OpenAI-compatible interface | **hosted free-tier key is the primary path** (keys in env); local Ollama as dev/fallback; **template (no-LLM) mode always works** and is the demo + failure path |
| Vision | same abstraction, only if a configured provider supports images | optional; must degrade gracefully |
| Storage | SQLite + file store | avoids hosted-DB setup; auth via signed sessions / JWT with seeded demo users |
| Maps | Leaflet + OpenStreetMap tiles; Overpass via backend proxy | attribution required (Should-tier) |
| Deploy | static frontend host + a container host for the API | API must fit free-tier memory (VERIFY; plan 512 MB–1 GB) |

## Hard technical constraints (brief §7.2)

- Measure embedding throughput on 1,000 texts **before** indexing, then size the index (restrict to deep categories, English, truncate ~128 tokens, cap per category e.g. 30k, or build on a free GPU notebook and download the index).
- The deployed API must not require a GPU.
- The app must work with no LLM (template mode) and with no photo/audio.
- Provide a demo mode: cached responses for 5–8 scripted cases so the demo never depends on live API limits.

## Local runtimes (this machine, audit 2026-12-20)

macOS arm64, zsh. Present: uv 0.12.13, git 2.50.1, Docker CLI. **Node v22.24.0** installed user-space at `~/.local/node/bin` (on PATH via `.zshrc`). **No Homebrew.** ffmpeg to be provided as a PyPI package in the venv (`imageio-ffmpeg`/`static-ffmpeg`) rather than a system install. Ollama not installed (hosted key is primary; revisit only if a local LLM is needed). System Python is 3.9 — always use the uv-managed `.venv` (3.12).

## Commands (repo root)

- `make setup` — create `.venv` (Python 3.12 via uv), install API deps once `services/api` exists
- `make dev` — run API (and web, once it exists)
- `make test` — pytest unit tests
- `make lint` — ruff (python) + eslint (web once present)
- `make eval` — regenerate the evaluation suite into `eval/results/`

## Conventions

- API: REST under `/api`, JSON only, Pydantic-validated request/response; diagnosis responses validated against the strict report schema before leaving the service.
- Errors: `{ "error": { "code", "message" } }`; never leak stack traces.
- Model artefacts live outside git (`weights/`, gitignored); code references pinned model IDs/revisions recorded in `ATTRIBUTIONS.md`.
- Server-side keys only; rate limiting on all endpoints; the LLM has no tool access.

## Data

Open Repair Alliance v0.3 (Jul 2026), **CC BY-SA 4.0**. Obtained from the `openrepair/data` GitHub repo (Git LFS) into `data/raw/` (gitignored, never committed). Official `openrepair.org` form download may replace it later. Derived artefacts (cleaned subset, embeddings, trained model) are adaptations under CC BY-SA — publish only with attribution under the same licence.
