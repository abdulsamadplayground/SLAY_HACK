# FixFirst — plan to a fully AI-integrated platform

> Status date: 2026-12-21. Companion to `FixFirst_Development_Brief.md` and
> `docs/DEVELOPMENT_PLAN.md`. This plan sequences the remaining AI work and the
> guardrails each piece ships with. **Non-negotiables stay in force:** numbers
> come from code never the model; safety is deterministic; every input is
> untrusted; template mode must always work; every model recorded in
> `ATTRIBUTIONS.md` with an open licence before it ships.

## Where the AI stands today

| Component | State | Gap to "fully integrated" |
|---|---|---|
| Retrieval (embeddings + exact cosine over 102k ORA cases) | ✅ real, working | tune k / category routing; add country/year to results |
| Outcome prediction (calibrated TF-IDF+LR, masked, abstains) | ✅ real, working | monitor calibration; optional embedding model |
| Safety gate (deterministic YAML) | ✅ real, working | **stays deterministic — never an LLM** |
| LLM explanation | 🟡 infra ready, **dormant** (no key) | activate + validate + eval the prose path |
| Vision — quality flags | ✅ real | **hazard detection backend is off** (stub) |
| Vision — OCR (label text) | 🟡 hook present, no backend | wire an OCR backend |
| Audio — descriptor flags (librosa heuristics) | ✅ real | optional learned tagger (CLAP/YAMNet) for recall |
| Clarifying-question loop | ❌ not built | optional LLM-assisted intake refinement |

The architecture is already "AI-shaped and safe": every model slot is behind an
adapter with a template/empty fallback, so each item below is an *activation*,
not a rebuild.

---

## Phase 1 — Activate the LLM explanation path (highest value, lowest risk)

The provider (`fixfirst.explain.provider`) is OpenAI-compatible, key-gated, and
already constrained to prose-only JSON with no numbers, no verdicts, id-whitelist
and untrusted-input delimiting; validators reject bad drafts and fall back to
template. To finish:

1. **Supply a key** (`LLM_API_KEY` [+ `LLM_API_BASE_URL`, `LLM_MODEL`] in `.env`).
   Prefer an open/hosted model with an acceptable licence; Ollama for a local
   option. *(User-provided — the only external dependency.)*
2. **Document** the three env names in `.env.example` (currently unverified).
3. **Prompt-injection eval set**: extend the existing injection corpus with
   adversarial *case text* and *OCR text* and assert the LLM path never changes a
   verdict, never emits numbers, never cites an unknown id. Gate activation on it.
4. **LLM output eval** (brief §7, first-class): on a labelled sample, score
   faithfulness (every claim traces to a retrieved case or safe action), number
   leakage (must be zero), and reading level. Record under `eval/results/`.
5. **Latency / cost budget + graceful timeout** (already falls back; add a p95
   target and a circuit-breaker so a slow key can't stall intake).
6. **Caching** of identical (query, verdict, cases) → draft, to cut cost in demo.

Exit: LLM prose on by default when a key is set, proven safe by eval, template
fallback unchanged.

## Phase 2 — Vision hazard detection (turn photos into safety evidence)

Today photos yield only non-escalating quality flags. To let a photo *legitimately*
escalate (e.g. `scorch_marks`, `exposed_wiring`, `swollen_battery`):

1. **Pick a CPU-friendly, open-licence backend** filtered to `PHOTO_HAZARD_VOCAB`
   (a small zero-shot classifier such as an open CLIP/SigLIP variant, prompted to
   the fixed hazard vocabulary; or a tiny fine-tuned head). The adapter already
   filters any output to the known vocabulary, so it can never invent a flag.
2. **Calibrate for precision over recall** — a false hazard flag wrongly
   escalates. Set a high confidence threshold; measure false-positive rate on
   benign appliance photos before enabling.
3. **Human-visible framing**: keep every finding `unverified`, shown as "what we
   noticed", never presented as a diagnosis.
4. **Eval**: a labelled hazard/benign photo set; report recall at a fixed,
   low false-positive budget. Ship behind a flag until it clears.

## Phase 3 — OCR + audio upgrade (recall, optional)

- **OCR**: wire an open OCR backend to the existing hook so model/label text
  enters retrieval and (as untrusted data) the LLM prompt. Already length-capped
  and delimited.
- **Audio learned tagger** (cut-line item): the librosa heuristics are robust but
  coarse. An open audio tagger (CLAP zero-shot, or YAMNet) could raise recall of
  grinding/rattling/electrical-buzz. Use the existing `audio-feasibility-test`
  skill to decide; keep the heuristic as the always-on fallback. Output still
  filtered to `AUDIO_HAZARD_VOCAB` → CHECK_FIRST only.

## Phase 4 — Clarifying loop + personalization (optional, Could-tier)

- **LLM-assisted intake**: when retrieval similarity is low or the model abstains,
  the LLM proposes *one* clarifying question (from a bounded template set, no free
  tool use) to improve the query. Strictly optional; never blocks a diagnosis.
- **Retrieval quality**: category-aware re-ranking, dedupe near-identical cases in
  the Explorer, surface country/year facets (needs ml `retrieve` to return them).

## Cross-cutting (applies to every phase)

- **Evaluation is the deliverable**, not an afterthought: each activated model
  ships with metrics in `eval/results/` and an honest failure analysis.
- **Attribution + licence** (`licence-check` skill) before anything ships; open
  licences only for the public demo.
- **Privacy**: media sanitised (EXIF/metadata stripped), uploads deleted after
  processing, nothing logged — already true; keep it true for new backends.
- **Determinism boundary**: no new AI component may read, set, or lower a safety
  verdict. The gate stays pure code.

## Suggested order & effort

1. Phase 1 (LLM activation + evals) — **do first**; mostly config + eval, unlocks
   the headline "AI explanation" with the key the user supplies.
2. Phase 2 (vision hazard) — highest *product* upside (photos become real safety
   signal); gated on a precision eval.
3. Phase 3 (OCR / audio tagger) — recall polish, cut-line safe.
4. Phase 4 (clarifying loop) — only if time allows before submission.
