<div align="center">

# 🔧 FixFirst

**Before you bin it, FixFirst it.**

A diagnosis engine for broken household devices — grounded in *real* repair records, with *measured* accuracy and a *deterministic* safety gate.

Built solo for **[SLAY HACKS 2026](https://devpost.com/)** (Devpost).

`Python 3.12` · `FastAPI` · `scikit-learn` · `sentence-transformers` · `React 18 + Vite` · `TypeScript` · `Tailwind`

</div>

---

## Table of contents

- [What it is](#what-it-is)
- [Why it's different](#why-its-different)
- [How it works](#how-it-works)
  - [System architecture](#system-architecture)
  - [End-to-end request flow](#end-to-end-request-flow)
  - [The safety gate](#the-safety-gate)
  - [Data → model → evaluation](#data--model--evaluation)
- [Measured results](#measured-results)
- [Feature tour](#feature-tour)
  - [Live Guided Repair](#live-guided-repair)
  - [Find repair help near you](#find-repair-help-near-you)
- [Repository map](#repository-map)
- [Getting started](#getting-started)
- [API surface](#api-surface)
- [Testing](#testing)
- [Safety, privacy & licensing](#safety-privacy--licensing)
- [Project status](#project-status)

---

## What it is

A person describes a faulty everyday device — a vacuum cleaner, power tool, or small kitchen appliance — and can optionally add photos and a short audio clip. FixFirst turns that evidence into a structured query, **retrieves similar real repair cases** from the [Open Repair Alliance](https://openrepair.org/) dataset, **predicts the repair outcome** (`fixed` / `repairable` / `end_of_life`) with **calibrated** probabilities, runs a **deterministic safety gate**, and returns a diagnosis report: a verdict, outcome odds *with sample size*, candidate causes *citing real cases*, an interactive Evidence Explorer, safe next steps, and real-world help.

When the next step is beyond a safe DIY action, it can hand off to a **[Live Guided Repair](#live-guided-repair)** agent — and when that reaches its limit, to a **[real repair shop near you](#find-repair-help-near-you)**.

The coding plan — architecture, spec breakdown, gates and timeline — is in [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md).

## Why it's different

> The thesis is **justifiability**. Not "one LLM guesses from a photo," but "grounded in real repairs, with measured accuracy on a held-out set, and honest about its limits."

Every number shown to a user traces back to **code or an evaluation file** — never to a language model. Concretely:

- **Safety is deterministic code**, never the LLM — pre- and post-LLM YAML rules, three verdicts, monotonic severity. See [`services/api/fixfirst/safety/`](services/api/fixfirst/safety/) and [`kb/safety_rules.yaml`](kb/safety_rules.yaml).
- **The LLM only writes prose.** All percentages, counts and sample sizes are injected by code; a validator *rejects* any model output that contains digits and falls back to a template. See [`services/api/fixfirst/explain/validators.py`](services/api/fixfirst/explain/validators.py).
- **The app works with no LLM and no media.** Template mode is both the demo path and the failure path — see [`services/api/fixfirst/explain/template.py`](services/api/fixfirst/explain/template.py).
- **Evaluation is a first-class deliverable**, not an afterthought — bootstrap confidence intervals, random *and* temporal splits, a leakage audit, and honest failure analysis. See [`eval/results/summary.md`](eval/results/summary.md).

---

## How it works

### System architecture

```mermaid
flowchart TB
    subgraph Client["apps/web — React + Vite PWA (mobile-first)"]
        Intake["Intake<br/>text · photos · audio · consent"]
        Report["Report + Evidence Explorer"]
        Repair["Live Guided Repair"]
        Passport["Diagnosis Passport"]
    end

    subgraph API["services/api — FastAPI (CPU-only)"]
        Validate["Intake & validation<br/>size/type · EXIF strip · consent"]
        Evidence["Evidence extractors<br/>text · photo · audio"]
        PreGate["Safety gate — PRE<br/>(YAML rules)"]
        Retrieve["Retrieval<br/>embeddings + index"]
        Predict["Outcome predictor<br/>(scikit-learn, calibrated)"]
        Explain["Explanation service<br/>LLM abstraction + validators<br/>+ TEMPLATE fallback"]
        PostGate["Safety gate — POST<br/>(re-check, escalate only)"]
        Help["Help service<br/>repair-café links · OSM lookup"]
    end

    subgraph Offline["Offline jobs (scripts, not runtime)"]
        Ingest["ingest + clean"]
        Train["build index + train/calibrate"]
        Eval["evaluate → eval/results/"]
    end

    Intake --> Validate --> Evidence --> PreGate --> Retrieve --> Predict --> Explain --> PostGate --> Report
    Report --> Repair
    Report --> Help
    Report --> Passport
    DataRaw[("data/raw<br/>ORA CSV")] --> Ingest --> Train
    Train --> Eval
    Eval -.numbers.-> Report
```

Code: pipeline orchestration lives in [`services/api/fixfirst/pipeline.py`](services/api/fixfirst/pipeline.py); routes in [`services/api/fixfirst/routes.py`](services/api/fixfirst/routes.py); the ML serving adapter in [`ml/serving.py`](ml/serving.py).

### End-to-end request flow

```mermaid
sequenceDiagram
    actor U as User
    participant W as Web (PWA)
    participant A as API
    participant S as Safety gate
    participant R as Retrieval + Model
    participant L as LLM (or template)

    U->>W: category + text (+ photos/audio) + consent
    W->>A: POST /api/cases (multipart)
    A->>A: validate, strip EXIF, assemble evidence
    A->>S: pre-check(evidence)
    alt hard stop
        S-->>A: DO_NOT_DIY (no steps)
    else
        S-->>A: SAFE_TO_TRY | CHECK_FIRST
    end
    A->>R: query(category, evidence_text)
    R-->>A: top-k cases + stats + calibrated probs (or ABSTAIN)
    A->>L: explain(evidence, cases, stats, verdict, safe-actions)
    alt LLM ok & validators pass
        L-->>A: strict JSON (causes cite case_ids, steps = action_ids)
    else LLM off / invalid / timeout / contains numbers
        L-->>A: template report (deterministic)
    end
    A->>S: post-check(report text)
    S-->>A: verdict (escalate only, never relax)
    A-->>W: report JSON (mode: llm | template | demo)
    W-->>U: verdict → odds+n → causes → explorer → steps → help
```

### The safety gate

The highest-priority subsystem. It is **deterministic code** — the language model never decides a verdict and never emits a number.

```mermaid
flowchart TD
    E["Structured evidence<br/>category · text · photo flags · audio descriptor"] --> PRE{"Match hard-stop<br/>YAML rule?"}
    PRE -- yes --> DND["verdict = DO_NOT_DIY<br/>log rule_id · emergency msg if fire/smoke<br/>NO action_ids"]
    PRE -- no --> AMB{"Ambiguous<br/>(faint smell, intermittent)?"}
    AMB -- yes --> CF["verdict = CHECK_FIRST<br/>unplugged-only checks"]
    AMB -- no --> ST["verdict = SAFE_TO_TRY<br/>curated safe-actions only"]
    DND --> ENG["Explanation service<br/>(steps suppressed if DO_NOT_DIY)"]
    CF --> ENG
    ST --> ENG
    ENG --> POST{"Post-check report text<br/>new red flags?"}
    POST -- escalate --> RAISE["Raise verdict<br/>(monotonic: never lower)"]
    POST -- none --> OUT["Final report"]
    RAISE --> OUT
```

**Invariants (property-tested):** severity never decreases; no `action_id` ever appears in a `DO_NOT_DIY` report; every decision logs a `rule_id`. Untrusted input (user text, OCR, retrieved case text) is treated as data, never as instructions.

Code & rules: [`services/api/fixfirst/safety/gates.py`](services/api/fixfirst/safety/gates.py) · [`services/api/fixfirst/safety/registry.py`](services/api/fixfirst/safety/registry.py) · [`kb/safety_rules.yaml`](kb/safety_rules.yaml) · [`kb/safe_actions.yaml`](kb/safe_actions.yaml) · steering doc [`docs/steering/safety.md`](docs/steering/safety.md). Tests: [`tests/test_safety_gates.py`](tests/test_safety_gates.py), [`tests/test_safety_inputs.py`](tests/test_safety_inputs.py), corpus in [`tests/safety_corpus.py`](tests/safety_corpus.py).

### Data → model → evaluation

```mermaid
flowchart LR
    RAW[("data/raw<br/>ORA v0.3 · 416,282 rows")] --> CLEAN["Clean<br/>electrical · en · map status<br/>drop short/unknown/dupes · scrub PII"]
    CLEAN --> AUDIT["Leakage audit<br/>mask fix-describing phrases"]
    AUDIT --> PROFILE["docs/data-profile.md"]
    AUDIT --> SPLIT["Splits<br/>random 15/15 + temporal"]
    SPLIT --> EMB["Embeddings<br/>all-MiniLM-L6-v2"]
    EMB --> IDX["Vector index"]
    SPLIT --> MODELS["Train M1/M2/M3<br/>calibrate · pick by log loss"]
    IDX --> RETR["Retrieval + stats-in-code"]
    MODELS --> EVALH["Eval harness<br/>acc·F1·logloss·Brier·ECE<br/>bootstrap CIs · coverage"]
    RETR --> EVALH
    EVALH --> GATE{"Gate 1<br/>beat majority on<br/>log loss AND macro-F1?"}
    GATE -- pass --> GO["Full predictive product"]
    GATE -- fail --> PLANA["Plan A:<br/>retrieval-only explorer"]
```

Code: ingestion [`ml/ingest.py`](ml/ingest.py) · cleaning [`ml/clean.py`](ml/clean.py) · leakage audit [`ml/leakage_audit.py`](ml/leakage_audit.py) · embeddings [`ml/embed.py`](ml/embed.py) · retrieval index [`ml/retrieval/index.py`](ml/retrieval/index.py) · training [`ml/train.py`](ml/train.py) · models [`ml/models.py`](ml/models.py) · eval harness [`eval/scripts/run_eval.py`](eval/scripts/run_eval.py). Data profile: [`docs/data-profile.md`](docs/data-profile.md).

---

## Measured results

> All figures are produced by [`make eval`](Makefile) and written to [`eval/results/`](eval/results/). They are never hand-edited. Source: ORA v0.3 `eee` aggregate, **102,101** cleaned cases, seed `20261220`.

**Gate 1 — classifier beats the majority baseline? ✅ PASS** (must beat baseline on *both* log loss and macro-F1):

| split | model log loss | baseline log loss | model macro-F1 | baseline macro-F1 | pass |
|---|---|---|---|---|:--:|
| random | 0.6955 | 1.0174 | 0.6682 | 0.2303 | ✅ |
| temporal | 0.6623 | 1.0041 | 0.6757 | 0.2353 | ✅ |

**Production model** — `m1_tfidf_lr`, isotonic calibration, leakage-masked (the honest variant: fix-describing phrases like *"replaced"* / *"beyond repair"* are masked out before training), on the random test split:

| metric | value |
|---|---|
| accuracy | 71.7% |
| macro-F1 (95% CI) | 0.668 [0.661, 0.676] |
| log loss (95% CI) | 0.696 [0.680, 0.711] |
| Brier score | 0.388 |
| expected calibration error (ECE) | 0.040 |
| abstention coverage | 92.0% answered — 74.3% accuracy *on answered* |

Full tables (both splits, all three candidate models, leakage-audit deltas, and per-class failure analysis) are in [`eval/results/summary.md`](eval/results/summary.md) and the machine-readable [`eval/results/metrics.json`](eval/results/metrics.json). The LLM-vs-template explanation evaluation is in [`eval/results/llm_explanation_eval.md`](eval/results/llm_explanation_eval.md).

**Safety gate:** the backend suite is **182 tests, all passing**, including **12/12** prompt-injection inputs and the DO_NOT_DIY / SAFE_TO_TRY / CHECK_FIRST corpus.

---

## Feature tour

### Live Guided Repair

An optional, scripted-first guided-repair session that only ever surfaces **curated, safety-approved steps**. The app owns a server-validated [state machine](services/api/fixfirst/repair/state_machine.py) and a [repair plan builder](services/api/fixfirst/repair/plan.py); the agent provider only *explains* approved actions — it can never invent a step. It runs with **no provider at all** (scripted mode), and when a key is present it can run as a live LLM agent that reads a camera frame, validates the user's result, and **refuses to advance on an unclear or hazardous frame**. The design is written up in [`docs/specs/s13-live-guided-repair/spec.md`](docs/specs/s13-live-guided-repair/spec.md).

```mermaid
stateDiagram-v2
    [*] --> SAFETY_CHECK
    SAFETY_CHECK --> DEVICE_IDENTIFICATION
    DEVICE_IDENTIFICATION --> READY
    READY --> INSTRUCTION_ACTIVE
    INSTRUCTION_ACTIVE --> WAITING_FOR_USER
    WAITING_FOR_USER --> VISUAL_VERIFICATION
    VISUAL_VERIFICATION --> STEP_COMPLETED: frame clear & safe
    VISUAL_VERIFICATION --> WAITING_FOR_USER: unclear / uncertain
    STEP_COMPLETED --> READY
    READY --> ESCALATED: beyond safe DIY
    ESCALATED --> [*]: hand off to experts
```

Code: session orchestration [`services/api/fixfirst/repair/service.py`](services/api/fixfirst/repair/service.py) · agent providers [`services/api/fixfirst/repair/agent.py`](services/api/fixfirst/repair/agent.py) · UI in [`apps/web/src/components/repair/`](apps/web/src/components/repair/). Tests: [`tests/test_repair_sessions.py`](tests/test_repair_sessions.py).

### Find repair help near you

When a device needs a professional, FixFirst finds real, nearby repair shops and community repair events — using the **keyless, free** [OpenStreetMap](https://www.openstreetmap.org/) stack ([Nominatim](https://nominatim.openstreetmap.org/) for geocoding + [Overpass](https://overpass-api.de/) for `craft=electronics_repair` / `shop=appliance` within ~5 km). No API key, no billing, ODbL-attributed. The decision and query are documented in [`docs/TECHNICIAN_PORTAL_BRAINSTORM.md`](docs/TECHNICIAN_PORTAL_BRAINSTORM.md).

Code: [`services/api/fixfirst/nearby.py`](services/api/fixfirst/nearby.py) · UI [`apps/web/src/components/report/`](apps/web/src/components/report/). Tests: [`tests/test_nearby.py`](tests/test_nearby.py).

---

## Repository map

```
apps/web/        React + Vite + TS PWA (mobile-first)
services/api/    FastAPI: intake, pipeline, safety, endpoints
  └─ fixfirst/
     ├─ pipeline.py        orchestration spine
     ├─ routes.py          HTTP surface
     ├─ safety/            deterministic safety gate
     ├─ explain/           LLM provider + validators + template
     ├─ repair/            Live Guided Repair (sessions, state machine, agent)
     ├─ nearby.py          OSM repair-shop lookup
     └─ schema.py          Pydantic report model
ml/              embeddings, retrieval index, training, calibration, audio, vision
kb/              safe-action library + safety rules (YAML)
data/            raw/ (ORA, gitignored) · cleaned/ (derived, gitignored)
eval/            scripts/ (harness) · results/ (metrics json + md)
docs/            DEVELOPMENT_PLAN · steering/ · specs/ · decisions.md · data-profile.md
```

Per-area steering lives in [`docs/steering/`](docs/steering/): [product](docs/steering/product.md) · [tech](docs/steering/tech.md) · [safety](docs/steering/safety.md) · [security & privacy](docs/steering/security-privacy.md) · [ML guidelines](docs/steering/ml-guidelines.md) · [testing](docs/steering/testing.md) · [UI guidelines](docs/steering/ui-guidelines.md). Specs S0–S13 are under [`docs/specs/`](docs/specs/).

---

## Getting started

**Requirements:** [`uv`](https://docs.astral.sh/uv/), Node ≥ 22, Python 3.12 (managed by `uv`). No Homebrew needed; `ffmpeg` arrives via a PyPI package in the venv.

```bash
make setup            # create .venv (Python 3.12) via uv + install web deps
cp .env.example .env  # fill in placeholders; never commit .env
```

The `.env` holds an optional OpenAI-compatible LLM key. **Without it the app still runs fully in template mode.**

```bash
make dev    # run API + web dev servers together
make api    # API only  (http://localhost:8000)
make web    # web only  (http://localhost:5173)
```

The ML artefacts (vector index + calibrated model) are offline-built and gitignored; regenerate them with:

```bash
make ingest   # clean ORA → data/cleaned/
make train    # build index + train & calibrate models
make eval     # reproduce eval/results/ from scratch
```

## API surface

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | liveness + LLM status (`llm_enabled`, model) |
| `POST` | `/api/cases` | run a diagnosis (multipart: text + optional photos/audio) |
| `GET` | `/api/nearby` | nearby repair shops (`?postcode=&category=`) |
| `POST` | `/api/sessions` | start a Live Guided Repair session |
| `GET` | `/api/sessions/{id}` | session state |
| `POST` | `/api/sessions/{id}/advance` | advance the state machine |
| `POST` | `/api/sessions/{id}/turn` | submit a camera frame / user turn |
| `POST` | `/api/sessions/{id}/complete` | mark a step/session complete |
| `GET` | `/api/sessions/{id}/summary` | honest session summary |

All routes are defined in [`services/api/fixfirst/routes.py`](services/api/fixfirst/routes.py).

## Testing

```bash
make test        # pytest (182 backend tests) + ml/ + web vitest
make lint        # ruff + eslint
make pre-commit  # lint + test + secrets scan
```

Backend tests live in [`tests/`](tests/) and [`ml/tests/`](ml/tests/); web tests sit beside their components under [`apps/web/src/`](apps/web/src/). CI runs in [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

## Safety, privacy & licensing

- **Safety** is deterministic and tested on a dangerous/benign/injection corpus — details in [`docs/steering/safety.md`](docs/steering/safety.md).
- **Privacy:** photos are EXIF-stripped on upload ([`services/api/fixfirst/uploads.py`](services/api/fixfirst/uploads.py)); media is treated as temporary. See [`docs/steering/security-privacy.md`](docs/steering/security-privacy.md).
- **Secrets** live only in `.env` (gitignored). Never commit secrets, raw ORA data, derived subsets, or model weights.
- **Attribution:** every model, dataset and asset is recorded in [`ATTRIBUTIONS.md`](ATTRIBUTIONS.md). The ORA dataset is **CC BY-SA 4.0**; derived artefacts inherit ShareAlike. OpenStreetMap data is **ODbL**.

## Project status

Built against the spec breakdown in [`docs/DEVELOPMENT_PLAN.md`](docs/DEVELOPMENT_PLAN.md) (specs S0–S13):

| Spec | Area | Status |
|---|---|:--:|
| [S0](docs/specs/s0-repo-and-environment/) | Repo & environment | ✅ |
| [S1](docs/specs/s1-ora-data-ingestion/) | ORA data ingestion | ✅ |
| [S2](docs/specs/s2-retrieval-and-outcome-model/) | Retrieval & outcome model (Gate 1 ✅) | ✅ |
| [S3](docs/specs/s3-evaluation-harness/) | Evaluation harness | ✅ |
| [S4](docs/specs/s4-safety-gate/) | Safety gate | ✅ |
| [S5](docs/specs/s5-diagnosis-service/) | Diagnosis service | ✅ |
| [S6](docs/specs/s6-web-app-core/) | Web app core | ✅ |
| [S7](docs/specs/s7-interactive-explanation/) | Interactive explanation | ✅ |
| [S8](docs/specs/s8-photo-and-audio-evidence/) | Photo & audio evidence | ✅ |
| [S9](docs/specs/s9-real-world-help/) | Real-world help + passport | ✅ |
| [S13](docs/specs/s13-live-guided-repair/) | Live Guided Repair | ✅ |

---

<div align="center">

**FixFirst** — grounded, measured, and honest about what it doesn't know.

Open Repair Alliance data © its contributors, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Map data © OpenStreetMap contributors, [ODbL](https://opendatacommons.org/licenses/odbl/).

</div>
