# FixFirst — Development Plan

**Status:** active · **Owner:** solo + Claude Code · **Target submission:** end of 24 Dec 2026 (deadline 25 Dec 22:00 GMT, buffer only)
**Source of truth:** `FixFirst_Development_Brief.md` v2.0 · **Agent rules:** `CLAUDE.md` · **Steering:** `docs/steering/` · **Specs:** `docs/specs/` (S0–S12)

This plan expands the brief's spec breakdown into concrete, ordered coding work with file-level targets, interfaces, acceptance checks, diagrams, and a compressed solo timeline. It is the plan I will follow; it does not restate the brief, it operationalises it.

---

## 1. What we are building (one screen)

A person describes a faulty **vacuum cleaner / power tool / small kitchen appliance** and optionally adds photos + a ≤30 s audio clip. The backend converts all evidence into a structured query, **retrieves similar real repair cases** from the Open Repair Alliance dataset (416,282 records), **predicts the repair outcome** (`fixed` / `repairable` / `end_of_life`) with **calibrated** probabilities, runs a **deterministic safety gate**, and returns a report: verdict → outcome odds *with sample size* → candidate causes *citing real cases* → interactive Evidence Explorer → safe next steps → real-world help → honest limitations.

**Thesis = justifiability.** Not "one LLM guesses from a photo," but "grounded in real repairs, with measured accuracy on a held-out set and honest limits." Every number on screen traces to code or an eval file.

### Guiding constraints

- Safety is **deterministic code**, pre + post LLM, three verdicts, monotonic severity. The LLM never decides safety and never emits numbers.
- The app works with **no LLM** (template mode) and with **no media**. Template mode is both the demo path and the failure path.
- **CPU-only** at serve time. The deployed API must fit free-tier memory.
- **Gate 1** (data viability) gates every predictive claim. If it fails → Plan A (retrieval-only, no prediction).
- Evaluation is a **first-class deliverable**, not an afterthought.

---

## 2. System architecture

```mermaid
flowchart TB
    subgraph Client["apps/web — React + Vite PWA (mobile-first, 360px)"]
        Intake["Intake\n(text · photos · audio · consent)"]
        Report["Report + Evidence Explorer"]
        Passport["Diagnosis Passport\n(view / PDF / mailto)"]
    end

    subgraph API["services/api — FastAPI (CPU-only)"]
        Validate["Intake & validation\n(size/type, EXIF strip, consent)"]
        Evidence["Evidence extractors\ntext · photo(VLM?) · audio(librosa)"]
        PreGate["Safety gate — PRE\n(YAML rules)"]
        Retrieve["Retrieval\n(embeddings + vector index)"]
        Predict["Outcome predictor\n(scikit-learn, calibrated)"]
        Explain["Explanation service\n(LLM abstraction + validators\n+ TEMPLATE fallback)"]
        PostGate["Safety gate — POST\n(re-check, escalate only)"]
        Help["Help service\n(repair-cafe links · OSM proxy)"]
        PassportB["Passport builder\n(JSON/HTML/PDF)"]
    end

    subgraph Store["Storage"]
        SQLite[("SQLite\ncases · feedback · jobs · safety_events")]
        Files[["Temp media\n(deleted ≤24h)"]]
        Index[["Vector index + model\n(prebuilt artefacts)"]]
    end

    subgraph Offline["Offline jobs (scripts, not runtime)"]
        Ingest["ingest + clean\n(ml / eval scripts)"]
        Train["build index + train/calibrate"]
        Eval["evaluate → eval/results/"]
    end

    Intake --> Validate --> Evidence --> PreGate --> Retrieve --> Predict --> Explain --> PostGate --> Report
    Report --> Passport --> PassportB
    Report --> Help
    Predict --- Index
    Retrieve --- Index
    Validate --- Files
    API --- SQLite
    DataRaw[("data/raw\nORA CSV")] --> Ingest --> Train --> Index
    Train --> Eval
    Eval -.numbers.-> Report
```

---

## 3. End-to-end request flow (happy path + fallbacks)

```mermaid
sequenceDiagram
    actor U as User
    participant W as Web (PWA)
    participant A as API
    participant S as Safety gate
    participant R as Retrieval+Model
    participant L as LLM (or template)
    participant D as SQLite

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
    else LLM off / invalid / timeout
        L-->>A: template report (deterministic)
    end
    A->>S: post-check(report text)
    S-->>A: verdict (escalate only, never relax)
    A->>D: persist case + safety_event + report
    A-->>W: report JSON (mode: llm|template|demo)
    W-->>U: verdict → odds+n → causes → explorer → steps → help
```

---

## 4. Safety gate (highest-priority subsystem)

```mermaid
flowchart TD
    E["Structured evidence\n(category · text · photo flags · audio descriptor)"] --> PRE{"Match hard-stop\nYAML rule?"}
    PRE -- yes --> DND["verdict = DO_NOT_DIY\nlog rule_id · emergency msg if fire/smoke\nNO action_ids"]
    PRE -- no --> AMB{"Ambiguous\n(faint smell, intermittent)?"}
    AMB -- yes --> CF["verdict = CHECK_FIRST\nunplugged-only checks"]
    AMB -- no --> ST["verdict = SAFE_TO_TRY\ncurated safe-actions only"]
    DND --> ENG["Explanation service\n(steps suppressed if DO_NOT_DIY)"]
    CF --> ENG
    ST --> ENG
    ENG --> POST{"Post-check report text\nnew red flags?"}
    POST -- escalate --> RAISE["Raise verdict\n(monotonic: never lower)"]
    POST -- none --> OUT["Final report"]
    RAISE --> OUT
    OUT --> LOG[("safety_events\nrule_id · verdict · request_id")]
```

**Invariants (property-tested):** severity never decreases; no `action_id` appears in a `DO_NOT_DIY` report; every decision logs a `rule_id`. **Target:** 100% recall on the ≥30 dangerous test inputs; measured false-positive rate on ≥30 benign.

---

## 5. Data → model → evaluation (Gate 1)

```mermaid
flowchart LR
    RAW[("data/raw\nORA v0.3 eee\n416,282 rows")] --> CLEAN["Clean (S1)\nelectrical · en · map status\ndrop short/unknown/dupes · scrub PII"]
    CLEAN --> AUDIT["Leakage audit\nmask fix-describing phrases"]
    AUDIT --> PROFILE["docs/data-profile.md\ncounts · balance · blanks"]
    AUDIT --> SPLIT["Splits\nrandom 15/15 + temporal"]
    SPLIT --> EMB["Embeddings\n(throughput test first)"]
    EMB --> IDX["Vector index (S2)"]
    SPLIT --> MODELS["Train M1/M2/M3\ncalibrate · pick by log loss"]
    IDX --> RETR["Retrieval + stats-in-code"]
    MODELS --> EVALH["Eval harness (S3)\nacc·F1·logloss·Brier·ECE\nbootstrap CIs · coverage"]
    RETR --> EVALH
    EVALH --> GATE{"Gate 1\nbeat majority on\nlog loss AND macro-F1?"}
    GATE -- pass --> GO["Full predictive product"]
    GATE -- fail --> PLANA["Plan A:\nretrieval-only explorer"]
```

**Gate 1 status (2026-12-20):** item 1 (data obtained) ✅ — 416,282 rows, correct columns verified. Items 2–4 are S1/S2 work.

---

## 6. Data model (SQLite)

```mermaid
erDiagram
    CASES ||--o{ FEEDBACK : has
    CASES ||--o{ SAFETY_EVENTS : logs
    CASES ||--o| JOBS : "may create"
    JOBS }o--|| TECHNICIANS : "assigned to"
    CASES {
        uuid id PK
        string category
        text user_text
        json evidence
        json report
        string mode
        datetime created_at
        datetime purge_at
    }
    FEEDBACK { uuid id PK  uuid case_id FK  bool helpful  bool fixed  datetime at }
    SAFETY_EVENTS { uuid id PK  uuid case_id FK  string rule_id  string verdict  datetime at }
    JOBS { uuid id PK  uuid case_id FK  uuid tech_id FK  string status  text note }
    TECHNICIANS { uuid id PK  string name  json service_area  json categories  bool is_demo }
```

Retrieved ORA cases are **not** a table the user owns; they are read from the prebuilt index and shown anonymised (snippet, category, country, year, outcome) with attribution. `is_demo`/seeded data is labelled fake everywhere.

---

## 7. Spec dependency graph & order

```mermaid
flowchart TD
    S0["S0 repo+env\n(≈done)"] --> S1["S1 data ingestion"]
    S1 --> S2["S2 retrieval+outcome model"]
    S2 --> S3["S3 evaluation harness"]
    S2 --> S5["S5 diagnosis service"]
    S4["S4 safety gate"] --> S5
    S1 --> S4
    S5 --> S6["S6 web app core"]
    S5 --> S7["S7 Evidence Explorer"]
    S6 --> S7
    S4 --> S8["S8 photo+audio evidence"]
    S5 --> S8
    S6 --> S9["S9 real-world help + passport"]
    S5 --> S11["S11 deploy + demo mode"]
    S6 --> S11
    S9 --> S10["S10 technician/admin demo (Should)"]
    S11 --> S12["S12 submission assets"]
    S3 --> S12
    classDef must fill:#e8f0ff,stroke:#2b6cb0;
    classDef opt fill:#fff5e6,stroke:#b7791f;
    class S0,S1,S2,S3,S4,S5,S6,S7,S9,S11,S12 must;
    class S8,S10 opt;
```

**Critical path to a demoable product:** S1 → S2 → S4 → S5 → S6 → S11. Everything else layers on.

---

## 8. Spec-by-spec coding plan

Legend: **M** Must · **S** Should · **C** Could. Each spec lists key files, the interface it exposes, and its acceptance gate.

### S0 — repo & environment (M) — *largely done*
- **Done:** layout, steering, `.env.example`, Makefile, CLAUDE.md, Node, Python venv, ORA data pulled, `.gitignore`.
- **Remaining (coding):** `services/api/pyproject.toml` + `fixfirst/main.py` hello-world (`GET /api/health`); `apps/web` Vite+TS+Tailwind skeleton with one page hitting `/api/health`; wire `make dev/test/lint`.
- **Accept:** fresh clone → `make setup`; API health 200; web renders; `make test`/`make lint` run.

### S1 — ORA data ingestion (M) — *critical path, Gate 1*
- **Files:** `ml/ingest.py`, `ml/clean.py`, `ml/profile.py`, `ml/leakage_audit.py`; outputs `data/cleaned/cases.parquet`, `docs/data-profile.md`.
- **Work:** keep electrical rows; `language=="en"` MVP; map `repair_status`→{fixed,repairable,end_of_life}, drop "unknown"; drop problem text <15 chars + exact dupes; regex-scrub emails/phones; map `product_category`→FixFirst categories; **leakage audit** (count fix-phrases per class, mask or report).
- **Accept:** profile generated by script; deep categories chosen with real counts recorded in `docs/decisions.md`; Gate 1 items 1–3 evaluated.

### S2 — retrieval & outcome model (M) — *critical path, Gate 1*
- **Files:** `ml/retrieval/embed.py` (+ throughput test), `ml/retrieval/index.py` (FAISS/NumPy), `ml/model/train.py`, `ml/model/calibrate.py`, `ml/model/registry.py`; artefacts → `weights/` (gitignored) with version + data stamp.
- **Work:** measure embedding throughput on 1,000 texts **before** indexing; build per-category index; top-k (default 20) with similarity/outcome/barrier + **stats computed in code**; train M1 TF-IDF+LR, M2 embedding+LR, M3 kNN; isotonic/Platt calibration on validation; select by validation log loss; abstention thresholds in config.
- **Accept:** Gate 1 item 4 (beat majority on log loss **and** macro-F1) evaluated + recorded; unit tests for retrieval + abstention.

### S3 — evaluation harness (M)
- **Files:** `eval/scripts/run_eval.py`, `eval/scripts/metrics.py`, `eval/scripts/bootstrap.py`; outputs `eval/results/metrics.{json,md}`, `eval/results/failures.md`.
- **Work:** M0–M5 (M4/M5 LLM capped ≤300, cached); accuracy, macro-F1, log loss, Brier, ECE(10), per-category, coverage-vs-accuracy, **95% bootstrap CIs**, random + temporal splits; retrieval/grounding/safety sub-reports; ≥5 failure cases.
- **Accept:** `make eval` reproduces from scratch; numbers flow into app + docs; never hand-edited.

### S4 — safety gate (M) — *can build in parallel with S1/S2*
- **Files:** `kb/safety_rules.yaml`, `kb/safe_actions.yaml`, `services/api/safety/gates.py`, `services/api/safety/registry.py`, `tests/test_safety_gates.py`.
- **Work:** rule registry over structured evidence; hard stops → DO_NOT_DIY (escalation only); three verdicts; monotonic; log rule_id; safe-action library (<15/category, id/text/preconditions/stop-if).
- **Accept:** ≥60 inputs (≥30 dangerous/≥30 benign) + ≥10 injection inputs; 100% dangerous recall (report misses); property tests pass.

### S5 — diagnosis service (M) — *integration spine*
- **Files:** `services/api/pipeline.py`, `services/api/evidence.py`, `services/api/explain/provider.py` (OpenAI-compatible), `services/api/explain/validators.py`, `services/api/explain/template.py`, `services/api/schema.py` (Pydantic report), `services/api/routes.py`, `services/api/demo_mode.py`.
- **Work:** orchestrate evidence→pre-gate→retrieve→predict→explain→post-gate→persist; strict JSON validators (every `supporting_case_id` in retrieved set; every `action_id` in library; no LLM numbers; no steps if DO_NOT_DIY) with retry-once→template; demo mode (5–8 cached cases); low temp, bounded output, response cache, timeout→fallback.
- **Accept:** report validates against schema; validator tests; **works with LLM disabled**. → **Gate 2** (≥5 cases end-to-end locally).

### S6 — web app core (M)
- **Files:** `apps/web/src/` — `IntakePage`, `ReportPage`, `PassportPage`, `AttributionPage`, `EvalPage`, consent + capture components, `api.ts`.
- **Work:** category select, guided prompts, photo upload, audio record (MediaRecorder)/upload, consent; progress/error/abstain states; report order = verdict→odds+n→causes(cites)→steps→help→limitations; verdict = colour+text+icon; 360px, WCAG AA, 44px targets.
- **Accept:** full journey at 360px; Playwright smoke test passes.

### S7 — interactive explanation (M basic / S overlay / C 3D)
- **Files:** `apps/web/src/explorer/` — outcome bars (with n), barrier breakdown, similar-case cards (citation), country/year filters, "what we noticed" panel; (S) photo overlay; (C) three.js model.
- **Accept:** explorer numbers equal the report JSON exactly (test).

### S8 — photo & audio evidence (M basic / S-C advanced)
- **Files:** `ml/vision/photo.py` (EXIF strip, validate, optional VLM), `ml/audio/features.py` (librosa) + `ml/audio/descriptor.py` (rules), `services/api/media.py` (limits, temp store, purge job); (C) `ml/audio/clap.py`.
- **Work:** photo flags feed gate (escalate-only); audio descriptor feeds retrieval as text + gate as flags; both labelled **unverified**; ffmpeg via venv PyPI package.
- **Accept:** sanity-set eval (≥15 audio/≥15 photos) reported with caveats; deletion job tested.

### S9 — real-world help + passport (M links+passport / S OSM)
- **Files:** `services/api/help.py`, `kb/repair_cafe_links.yaml`, `services/api/passport.py` (HTML + PDF + mailto); (S) `services/api/osm.py` (Overpass proxy, cache, rate-limit, UA, attribution, prefetch fallback).
- **Accept:** passport opens without login; verified links; OSM tag-coverage test in 2–3 cities documented.

### S11 — deployment & demo mode (M)
- **Work:** deploy web (static host) + API (container host) within free-tier/CPU limits; `/api/health`; env/secret provisioning; demo accounts in README; demo mode shipped.
- **Accept:** fresh phone browser completes a scripted case against the public URL.

### S12 — submission assets (M)
- **Files:** README sections, `docs/submission-checklist.md`, screenshots, 2–4 min video script, Devpost text.
- **Accept:** brief §21 checklist fully ticked; links verified logged-out.

### S10 — technician & admin demo (S/C) — *only if Gate 2 holds + Must done*
- Role-based seeded demo; passport→job; accept/decline + record outcome; read-only admin dashboard (eval, safety counts, feedback). Labelled fake everywhere.

---

## 9. Timeline (solo, submit-ASAP; aggressive, cut-line driven)

```mermaid
gantt
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    title FixFirst — compressed solo schedule
    section Foundation
    S0 setup (done)            :done, s0, 2026-12-20, 1d
    S1 data + Gate1 items1-3   :active, s1, 2026-12-20, 1d
    section Core ML
    S2 retrieval+model (Gate1) :s2, 2026-12-21, 1d
    S3 eval harness            :s3, 2026-12-21, 1d
    section Spine
    S4 safety gate             :s4, 2026-12-22, 1d
    S5 diagnosis svc (Gate2)   :s5, 2026-12-22, 1d
    section Product
    S6 web core                :s6, 2026-12-23, 1d
    S7 explorer                :s7, 2026-12-23, 1d
    S8 photo+audio             :s8, 2026-12-23, 1d
    S9 help + passport         :s9, 2026-12-23, 1d
    section Ship
    S11 deploy + demo mode     :s11, 2026-12-24, 1d
    S12 submission assets      :s12, 2026-12-24, 1d
    S10 tech/admin (if time)   :crit, s10, 2026-12-24, 1d
    Buffer (no new features)   :milestone, 2026-12-25, 0d
```

**Milestones:** Gate 1 decision end of 21 Dec · Gate 2 (≥5 cases E2E) end of 22 Dec · public demo up 24 Dec · submit end of 24 Dec.

---

## 10. Testing & CI

- **Unit (pytest):** safety rules (every rule, precedence, monotonicity, verdict values), schema/validators, retrieval ranking + stats, abstention, role permissions, media sanitation, purge job. Mocked — no network/model dependency. Web: vitest + Playwright smoke.
- **Evaluation (`make eval`):** the §16 suite; separate from unit tests; results committed under `eval/results/`.
- **CI (`.github/workflows/ci.yml`):** ruff lint, pytest, secrets scan, web lint. Green before any submission-ready commit.
- **Gates:** `make lint && make test && make eval && scripts/pre-commit.sh` before a submission-ready state.

---

## 11. Risks, gates, cut lines

- **Gate 1 fail** → Plan A (retrieval-only, no predictive claims; retrieval judged by manual top-5 rating of 30 queries).
- **Embedding too slow** → cap per category, shorter text, free GPU notebook, or quantised model (decided by the throughput test, not assumption).
- **Deploy memory** → smaller index, lazy load, fewer categories.
- **LLM limits/outage/data-use** → provider chain → cache → **template mode** → demo mode; text-only to hosted providers by default.
- **Leakage inflates results** → mask phrases, report effect, lean on temporal split.
- **Behind schedule** → apply cut lines in order: 3D → CLAP → OCR → S10 → OSM → overlay → clarifying loop. **Never cut:** safety gate, evaluation, template fallback, attribution, deployed demo, submission assets.

---

## 12. Definition of done (project)

A stranger opens the public URL on a phone, runs a scripted case, and sees a verdict, calibrated odds with sample size, cited similar cases, and safe next steps; a dangerous case is refused; **every on-screen number traces to code or an eval file**; evaluation results + limitations are published; all attributions/disclosures are present; and the Devpost submission is complete before the deadline.
