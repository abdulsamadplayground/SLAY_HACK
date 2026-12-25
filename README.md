<div align="center">

# 🔧 FixFirst

**Before you bin it, FixFirst it.**

A diagnosis engine for broken household devices — grounded in *real* repair records, with *measured* accuracy and a *deterministic* safety gate.

Built solo for **[SLAY HACKS 2026](https://devpost.com/)** (Devpost).

`Python 3.12` · `FastAPI` · `scikit-learn` · `sentence-transformers` · `React 18 + Vite` · `TypeScript` · `Tailwind`

### ▶️ [Try the live app](https://web-seven-liard-92.vercel.app) &nbsp;·&nbsp; 🔌 [API](https://vercel-api-eta-plum.vercel.app/api/health) &nbsp;·&nbsp; 📊 [Measured results](#measured-results)

*Mobile-first — open the live link on a phone for the intended experience. No account, no sign-in.*

</div>

---

## Table of contents

- [The problem](#the-problem)
- [What it is](#what-it-is)
- [Why it's different](#why-its-different)
- [See it in action](#see-it-in-action)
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
  - [Prerequisites](#prerequisites)
  - [1. Clone & install](#1-clone--install)
  - [2. Configure environment](#2-configure-environment)
  - [3. Run the app](#3-run-the-app)
  - [4. Reproduce the ML artefacts & evaluation](#4-reproduce-the-ml-artefacts--evaluation)
  - [Troubleshooting](#troubleshooting)
- [Deployment](#deployment)
- [API surface](#api-surface)
- [Testing](#testing)
- [Safety, privacy & licensing](#safety-privacy--licensing)
- [Project status](#project-status)

---

## The problem

Every year households throw away mountains of small electrical devices — the EU alone generates millions of tonnes of e-waste annually, and a large share of discarded appliances were **repairable**. People bin them anyway for two reasons:

1. **"Is it even worth fixing?"** There's no trustworthy, specific answer — just forum guesses and the manufacturer's incentive to sell you a new one.
2. **"Is it safe for *me* to open this?"** A swollen battery or a sealed mains housing is genuinely dangerous, and generic advice doesn't know the difference.

A single-shot "ask an LLM to look at a photo" tool makes this *worse*: it hallucinates confident diagnoses, invents success rates, and will happily walk someone into a hazard. The hard part isn't generating text — it's being **grounded** and **safe** enough to trust.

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

## See it in action

> Real captures of the [live deployment](https://web-seven-liard-92.vercel.app). The free tier runs in deterministic **template mode** — it abstains ("can't tell yet") rather than guessing when there aren't enough closely-matching records.

| | |
|---|---|
| **Landing — no account, no sign-in**<br/><img src="docs/screenshots/01-landing.jpg" alt="FixFirst landing page" width="420" /> | **Diagnosis report — verdict + calibrated odds**<br/><img src="docs/screenshots/02-report.jpg" alt="Diagnosis report with safety verdict and outcome odds" width="420" /> |
| **Evidence Explorer — every number is traceable**<br/><img src="docs/screenshots/03-evidence-explorer.jpg" alt="Evidence Explorer showing the real repair cases behind the estimate" width="420" /> | **Deterministic hard stop — swollen battery**<br/><img src="docs/screenshots/04-safety-hard-stop.jpg" alt="DO NOT DIY hard stop with emergency warning and no repair steps" width="420" /> |
| **Live Guided Repair — one safe step at a time**<br/><img src="docs/screenshots/05-guided-repair.jpg" alt="Live Guided Repair walking through a safe unplugged check" width="420" /> | **Nearby repair shops on an interactive map**<br/><img src="docs/screenshots/06-nearby-map.jpg" alt="Interactive OpenStreetMap map with numbered pins for nearby repair shops" width="420" /> |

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

Results render both as an accessible list **and** on an interactive [Leaflet](https://leafletjs.com/) map — enter a postcode, get the shops back as numbered pins:

<div align="center">
  <img src="docs/screenshots/06-nearby-map.jpg" alt="The nearby-repair-shops map: an interactive OpenStreetMap with numbered pins matching the result list, inside a SAFE-TO-TRY report" width="760" />
</div>

How the map is built — small, safe, and progressive:

- **Pins match the list.** Each shop is a numbered [`L.divIcon`](apps/web/src/components/report/ShopMap.tsx) whose number is the same as its row in the list below the map; the view auto-`fitBounds` around them (and zooms to a single result). Each pin opens a popup with the shop name, kind, distance, and a *"View on OpenStreetMap ↗"* link.
- **It's additive and accessible.** The list is the primary, screen-reader representation; the whole report works with the map absent. The map container is `role="img"` with a descriptive `aria-label`, and only mounts when shops actually carry coordinates.
- **Lazy & SSR-safe.** Leaflet and its CSS are brought in with a **dynamic `import()`** inside the effect, so they never enter the initial JS bundle (code-split into their own lazy chunk) and never execute during server-side rendering / the static view test.
- **Untrusted OSM text is escaped.** Shop names and kinds come from OpenStreetMap — treated as data, never markup. They pass through an `escapeHtml()` helper before being placed in popup HTML, and URLs are `encodeURI`-wrapped with `rel="noopener noreferrer"`.
- **Attribution is baked in.** The OSM tile layer carries the required `© OpenStreetMap contributors` credit (ODbL); recorded in [`ATTRIBUTIONS.md`](ATTRIBUTIONS.md) alongside Leaflet (BSD-2-Clause).

Code: map component [`apps/web/src/components/report/ShopMap.tsx`](apps/web/src/components/report/ShopMap.tsx) · list + wiring [`apps/web/src/components/report/NearbyShops.tsx`](apps/web/src/components/report/NearbyShops.tsx) · pin styles in [`apps/web/src/index.css`](apps/web/src/index.css) · backend lookup [`services/api/fixfirst/nearby.py`](services/api/fixfirst/nearby.py). Tests: [`tests/test_nearby.py`](tests/test_nearby.py) and [`apps/web/src/components/report/__tests__/nearby-shops.test.tsx`](apps/web/src/components/report/__tests__/nearby-shops.test.tsx) (map present with coordinates; omitted when they're absent).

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

Everything below is reproducible from a clean machine. The quick start (steps 1–3) gets the **full app running in template mode with zero external services** — no LLM key, no dataset download. Step 4 reproduces the ML artefacts and evaluation from the raw dataset.

> **Platform note:** developed on macOS (Apple Silicon) and Linux. On Windows, use **WSL2** — the `Makefile` and helper scripts are POSIX shell. Everything is CPU-only; no GPU required.

### Prerequisites

| Tool | Version | Why / install |
|---|---|---|
| [`uv`](https://docs.astral.sh/uv/) | latest | Manages the Python 3.12 venv & deps. `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| **Node.js** | ≥ 22 | Web app (Vite + React). [nodejs.org](https://nodejs.org/) or `nvm install 22` |
| **Python** | 3.12 | Installed *for you* by `uv` — no system Python needed |
| **git** | any | to clone |

No Homebrew, no system `ffmpeg`, and no database required — `ffmpeg` arrives as a PyPI wheel inside the venv, and all data is file-based.

### 1. Clone & install

```bash
git clone https://github.com/abdulsamadplayground/SLAY_HACK.git
cd SLAY_HACK
make setup            # creates .venv (Python 3.12) via uv + installs web deps
```

`make setup` runs [`scripts/setup.sh`](scripts/setup.sh): it creates the `uv`-managed virtualenv, installs the Python project (API + ML stack), and installs `apps/web` npm packages.

### 2. Configure environment

```bash
cp .env.example .env   # never commit .env — it is gitignored
```

The `.env` holds an **optional** OpenAI-compatible LLM key (`FIXFIRST_LLM_*`). **Leave it blank and the app runs fully** — the explanation service falls back to deterministic **template mode**, which is both the demo path and the failure path. A key only upgrades the *prose*; it can never change a verdict or a number.

### 3. Run the app

```bash
make dev     # API (background) + web dev server together  → http://localhost:5173
# or run them separately:
make api     # FastAPI only           → http://localhost:8000  (docs at /docs)
make web     # Vite dev server only    → http://localhost:5173  (proxies /api → :8000)
```

Open **http://localhost:5173** (or the live link above) and run a diagnosis. The repo ships with a committed **sample report** so the full predictive UI — calibrated odds, Evidence Explorer, Guided Repair — is explorable even before you build the ML artefacts. Ports are overridable: `API_PORT=9000 WEB_PORT=3000 make dev`.

### 4. Reproduce the ML artefacts & evaluation

The vector index, the calibrated model, and the raw dataset are **gitignored** (the dataset's CC BY-SA licence and size mean it isn't vendored). To rebuild everything from scratch:

**a. Get the dataset.** FixFirst uses the **Open Repair Alliance** aggregate. Download the open dataset from [openrepair.org/open-data](https://openrepair.org/open-data/) and place the electrical-&-electronic (`eee`) aggregate CSV at the exact path the config expects:

```
data/raw/OpenRepairData_v0.3_aggregate_202607_eee.csv
```

(The expected path is defined in [`ml/config.py`](ml/config.py) as `RAW_CSV`; if you have a different ORA release, update that one constant.)

**b. Build & evaluate:**

```bash
make ingest   # clean ORA → data/cleaned/  + regenerate docs/data-profile.md
make train    # build the vector index + train & calibrate M1/M2/M3, pick by log loss
make eval     # reproduce eval/results/ (metrics.json + summary.md) from scratch
```

The pipeline is deterministic (seed `20261220`): a fresh `make eval` reproduces the [Measured results](#measured-results) tables within bootstrap noise. Cleaning drops non-electrical / non-English / short / duplicate rows and scrubs PII; the leakage audit masks fix-describing phrases before training (see [`ml/leakage_audit.py`](ml/leakage_audit.py)).

### Troubleshooting

- **`venv missing - run: make setup`** — the Make targets look for `.venv/bin/*`; re-run `make setup`.
- **`node`/`npm: command not found`** — Node isn't on `PATH`. This repo expects user-space Node (e.g. `~/.local/node/bin` or `nvm`); ensure it's exported before `make web`.
- **Web can't reach the API** — the Vite dev server proxies `/api` to `http://localhost:8000`; make sure the API is up (`make api`) or override `VITE_API_TARGET`.
- **`FileNotFoundError` on `make ingest`** — the ORA CSV isn't at `data/raw/…_eee.csv`; see step 4a. You do **not** need the dataset for steps 1–3.
- **Port already in use** — set `API_PORT` / `WEB_PORT` as shown above.

---

## Deployment

The live demo is deployed on **[Vercel](https://vercel.com/)**, split into two projects wired together by a `/api/*` rewrite:

| Piece | Hosting | URL |
|---|---|---|
| Web (React PWA, static build) | Vercel static | [web-seven-liard-92.vercel.app](https://web-seven-liard-92.vercel.app) |
| API (FastAPI, Python serverless) | Vercel serverless | [vercel-api-eta-plum.vercel.app](https://vercel-api-eta-plum.vercel.app/api/health) |

The serverless entrypoint is [`deploy/vercel-api/index.py`](deploy/vercel-api/index.py); the rewrite that connects them is in [`apps/web/vercel.json`](apps/web/vercel.json). The deployed free tier runs in template mode (no LLM key in the hosted env), which is exactly the no-dependency path described above. CI (lint + tests + secrets scan) runs on every push via [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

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
