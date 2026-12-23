# S13 — Live Guided Repair

**Status:** Post-MVP / stretch. Spec only — not scheduled before the hackathon deadline (25 Dec 2026).
**Priority:** Should (stretch) per brief MoSCoW; never ahead of the Must-tier submission.
**Depends on:** S4 safety gate, S5 diagnosis service, S6 web core, S7 explanation, S9 real-world help.
**Owner:** solo.
**Source of truth for existing behaviour:** `CLAUDE.md` + `FixFirst_Development_Brief.md`.

> This spec is **tailored to the actual FixFirst codebase**, not a generic agent design. It
> deliberately front-loads everything that works *without* a paid realtime provider, so the
> feature is demoable and testable long before any live model is wired in — the same
> "template mode is the demo path and the failure path" discipline the rest of FixFirst uses.

---

## 1. One-paragraph summary

From a diagnosis report whose safety verdict permits DIY, the user can **Start Guided Repair**.
FixFirst builds a **structured repair plan** out of the report's already-approved safe actions,
opens a **repair session** governed by a server-side **state machine**, and walks the user through
one approved step at a time. An assistant layer — *scripted by default, optionally a live
voice + sampled-camera model* — explains each step, answers questions, asks for a clearer view,
interprets what the camera shows, and recommends *continue / clarify / stop / escalate*. **The
application, never the model, advances state or chooses actions.** At the end the user gets a
session summary recording what was attempted, completed, and left unresolved. Deterministic
safety (S4) stays authoritative throughout.

## 2. Why this fits FixFirst (design thesis)

FixFirst's whole premise is *justifiability*: code owns safety and numbers; the LLM only writes
prose. S13 extends that exact split into real time:

- The **repair plan is data**, assembled from `kb/safe_actions.yaml` entries, which already carry
  `id`, `text`, `preconditions`, and `stop_if`. The agent references actions by `id`; it cannot
  mint new ones. (Same rule as the explanation layer today.)
- The **state machine is code**, validated server-side. Model output is a *suggestion*; a
  transition only happens if the application's rules allow it.
- **Safety is unchanged.** S13 *consumes* the S4 verdict; it never recomputes or relaxes it.

This is the rare "AI agent" upgrade that makes the system *more* defensible, not less.

## 3. Non-negotiable invariants (inherited + new)

1. Deterministic S4 safety is authoritative. Severity is monotonic — a session can only escalate,
   never downgrade `DO_NOT_DIY` → `CHECK_FIRST` → `SAFE_TO_TRY`.
2. `DO_NOT_DIY` reports **cannot** start a session (button disabled; show S9 professional help).
3. Every active repair step references an existing `action_id` present in **this case's** plan.
   A model-proposed action id not in the plan is rejected → forces clarification, never executes.
4. No unrestricted/freeform repair instructions. The agent paraphrases curated `text`; it does not
   author new procedures. Opening mains-powered housings stays prohibited (library guarantees this).
5. The model never advances state, never marks a step complete, never claims a repair is *verified*.
   "Steps completed" and "user says it works" are recorded **separately**.
6. On any uncertainty — unclear frame, device differs from diagnosis, possible hazard — **do not
   advance**; ask or stop. High model confidence ≠ physical certainty.
7. If the safety service or plan is unavailable, **do not** continue DIY guidance.
8. The feature must work end-to-end in **scripted mode with no live provider** (demo + fallback).

## 4. What we reuse vs. what's new (grounded in the repo)

**Reuse (no change):**
- `kb/safe_actions.yaml` — the step library (`id`/`text`/`preconditions`/`stop_if`).
- S4 safety gate + verdicts; `fixfirst/schema.py` Pydantic models + the `explain/validators.py`
  validation pattern (whitelist / reject-and-fall-back).
- `LLMProvider` abstraction in `explain/provider.py` (its `.enabled` gating + template fallback is
  the exact shape the new `LiveAgentProvider` copies).
- React + Vite + TS frontend; `DiagnosisReport.tsx`; `HelpSection` eligibility logic.
- Demo mode (`demo_mode.py`) and the overall "degrade gracefully" posture.

**New (the real work), and two honest gaps from the audit:**
- **No persistence layer exists today** — cases are computed and returned, only `DEMO_CASES` is
  "stored", and deps are `fastapi`/`pydantic`/`httpx` (no DB). → S13 MVP uses an **in-memory
  session store** keyed like `DEMO_CASES`, with the data model (§7) shaped so a **SQLite** backend
  drops in later without schema change. No new dependency for the MVP.
- **The current provider is text-only** — realtime voice/vision is a new provider path, abstracted
  behind `LiveAgentProvider` (§8), not an extension of the text `LLMProvider`.
- New: `RepairSessionService`, `RepairPlanBuilder`, `RepairStateMachine`, structured agent I/O
  validator, ephemeral-token endpoint, and the Guided-Repair UI.

## 5. Eligibility & entry (Stage A)

On the report, add **Start Guided Repair**, gated by the existing verdict:

- `SAFE_TO_TRY` → enabled.
- `CHECK_FIRST` → enabled **only for the permitted preliminary checks**; the session starts in a
  restricted plan containing just those actions and will not proceed to broader guidance.
- `DO_NOT_DIY` → **disabled**, with the escalation text and S9 help shown instead.

Eligibility is decided server-side (don't trust the client): the `POST /sessions` call re-derives it
from the case's verdict + plan.

## 6. Repair-session state machine (§ core)

Explicit, server-validated. States:

```
CREATED → SAFETY_CHECK → DEVICE_IDENTIFICATION → READY
  → INSTRUCTION_ACTIVE → WAITING_FOR_USER → VISUAL_VERIFICATION → STEP_COMPLETED → READY
VISUAL_VERIFICATION → CLARIFICATION_REQUIRED → VISUAL_VERIFICATION      (inconclusive)
<any active> → ESCALATED      (hazard / device mismatch)
<any state>  → PAUSED | ABANDONED
READY (no steps left) → COMPLETED
```

Rules: transitions go through one `advance(session, event)` function with an explicit allow-table;
anything not in the table is a `409 invalid transition`. State persists so a reconnect resumes where
it left off. **Only the application calls `advance`.** The model's output is an input to it, never
a substitute for it.

## 7. Data model

Shaped for an in-memory dict MVP **and** a later SQLite table, identical fields:

```
RepairSession:
  id, case_id, user_session_id, status,
  safety_verdict,                 # snapshot of the S4 verdict at creation
  repair_plan,                    # ordered list[RepairStep], built from approved action_ids
  current_step_index, current_step_id,
  started_at, ended_at,
  provider, model, session_mode,  # "scripted" | "live"
  outcome_reported_by_user,       # user's yes/no the device works — separate from completion
  completion_status               # completed | abandoned | escalated

RepairStep:
  id, repair_session_id, action_id,     # MUST exist in kb/safe_actions.yaml for this category
  instruction,                          # curated text (paraphrasable), never freeform-authored
  preconditions, expected_observation, stop_conditions,
  status, started_at, completed_at,
  verification_result,                  # confirmed | uncertain | failed | not_applicable
  user_confirmation                     # user's explicit "done" — distinct from AI verification

RepairEvent:            # append-only audit; NO raw media, NO personal data
  id, repair_session_id, event_type, step_id, timestamp, structured_metadata
```

`RepairPlanBuilder`: `case → [RepairStep]` by resolving the report's approved `action_id`s against
the library (reusing S9/S5 wiring), preserving order, attaching `preconditions`/`stop_if`.

## 8. Assistant layer (scripted-first, provider-abstracted)

A new ABC mirroring `LLMProvider`:

```
class LiveAgentProvider(ABC):
    enabled: bool
    async def respond(ctx: AgentContext) -> AgentTurn: ...
```

- **`ScriptedAgentProvider` (default, always present):** deterministic — emits each step's curated
  text, canned clarifications, and template verification prompts. This is the demo path, the
  offline path, and what every automated test runs against. **No network, no cost.**
- **`LiveAgentProvider` impls (optional, paid, behind approval):** a realtime voice model with
  **on-demand sampled camera frames** (see §9). Default target **Gemini Live** (native audio+video,
  free tier, ~10× cheaper per minute); **OpenAI Realtime** is a drop-in alternative behind the same
  interface (reuses the existing OpenAI-compatible key; pricier; image frames). Selected by env,
  like the text provider.

**Structured output, validated like the explanation layer:**

```json
{ "intent": "instruction|clarification|verification|pause|escalation|completion",
  "message": "natural-language, user-safe",
  "requested_view": null,
  "proposed_action_id": null,            // MUST be in this session's plan or it is rejected
  "verification_status": "confirmed|uncertain|failed|not_applicable",
  "reasoning_summary": "short, no hidden chain-of-thought",
  "safety_flag": false }
```

A Pydantic validator (same spirit as `explain/validators.py`) enforces: valid enum, no fabricated
numbers in `message`, and `proposed_action_id ∈ plan`. A failing turn is dropped and the app asks
the user to clarify — it never advances on an invalid turn.

## 9. Visual verification (sampled frames, stated honestly)

Default is **voice-live + frame-on-demand**: the app captures a single camera frame when the agent
`requested_view` or the user taps "show result", and sends that frame for analysis — *not*
continuous video. This is cheaper, privacy-friendlier, and honest; the UI never implies continuous
vision. Verification returns observed findings, confidence, expected-vs-observed, whether the step
can be considered complete, whether clarification is needed, and whether to escalate. **Uncertain →
do not advance.** Confidence is never treated as physical certainty.

## 10. Provider, cost & privacy controls

- Ephemeral credentials minted by the backend (`POST /sessions/{id}/token`); **no key in the
  browser, ever.** Short TTL.
- Hard **session duration cap**, request timeout, per-session token/frame budget, visible usage
  warning, graceful disconnect, explicit termination, rate limiting.
- Explicit camera+mic consent; clear "sent to <provider>" disclosure; visible active-camera
  indicator; no background recording; **no raw media persisted by default**; no training use without
  explicit consent; transcript retention configurable + disclosed. (Reuses S8/S-privacy posture.)
- All of this is a **new paid service + likely new key → requires user approval** before wiring
  (CLAUDE.md rule). Scripted mode needs none of it.

## 11. API surface (additions only)

```
POST   /api/sessions                 # {case_id} → create (server re-checks eligibility), 403 if DO_NOT_DIY
GET    /api/sessions/{id}            # current state + plan + current step
POST   /api/sessions/{id}/advance    # {event} → validated transition (the ONLY way state moves)
POST   /api/sessions/{id}/turn       # {user_message?, frame?} → validated AgentTurn (scripted or live)
POST   /api/sessions/{id}/token      # mint ephemeral live-provider credential (live mode only)
POST   /api/sessions/{id}/complete   # {outcome_reported_by_user} → summary
GET    /api/sessions/{id}/summary    # session summary (steps attempted/completed/unresolved)
```

Kept entirely separate from `POST /cases`, so diagnosis never depends on any of this.

## 12. Frontend (components)

`GuidedRepairEntry` (the gated button), `RepairSessionScreen`, `CameraFeed` (+ active indicator),
`MicrophoneControl`, `RepairStepPanel`, `RepairProgress`, `AgentTranscript`, `SafetyStatusIndicator`,
`SessionControls` (pause/stop/resume), `RepairSummary`. Mobile-first, accessible, matches existing
Tailwind/`Section` patterns. Must complete a full **scripted** journey with no live provider.

## 13. Build phases (realistic solo effort)

| Phase | Scope | Est. | Hackathon? |
|---|---|---|---|
| 1 | Session model + in-memory store + state machine + `RepairPlanBuilder` + API + `ScriptedAgentProvider` + tests | ~3–5 d | **Only credible slice if time** |
| 2 | Guided-Repair UI, scripted end-to-end, camera/mic permission plumbing, pause/stop/resume | ~3–4 d | stretch |
| 3 | `LiveAgentProvider` (Gemini Live / OpenAI Realtime), ephemeral token, voice + frame-on-demand, structured-output validation | ~5–8 d | post |
| 4 | Visual verification loop, safety escalation, state enforcement hardening | ~4–6 d | post |
| 5 | 30+ scripted scenarios, evaluation report | ~2–3 d | post |

**Total ≈ 3–5 weeks.** Phase 1 is deliberately the whole value spine with zero paid dependency.

## 14. Testing (≥30 session cases)

Backend: schema, state-transition allow/deny table, safety enforcement (`DO_NOT_DIY` refusal,
`CHECK_FIRST` restriction, non-plan `action_id` rejection, monotonic verdict), plan builder,
provider timeout, persistence, reconnect/resume. Frontend: camera/mic permission, entry gating,
pause/stop, step progress, reconnect, mobile viewport. Integration: safe scripted repair,
unsafe→escalate, user interruption, inconclusive verification→clarify, provider outage→scripted
fallback, abandonment, completion. Include hallucination / unsupported-instruction cases (model
proposes an action not in plan → must be refused).

## 15. Scope boundaries (MVP)

**In:** existing categories only; existing safe-action library only; one plan per case;
user-initiated session; voice + sampled frames; step-by-step; questions; basic visual verification;
persistent progress; escalation; summary; scripted fallback.
**Out (initially):** autonomous/physical actuation; arbitrary disassembly; unrestricted web research
mid-session; categories beyond the current three; multiple concurrent agents; technician video
calls; persistent session recording; native mobile apps; electrical measurements; any claim that a
device is *certified safe* after repair.

## 16. Definition of done

Diagnosis journey still works unchanged; an eligible case starts Guided Repair using the original
diagnosis + approved actions; user can share live camera+mic; the agent speaks steps, answers
questions, and can request a clearer view; the app tracks the current step and verifies-or-clarifies;
S4 safety stays authoritative and unsafe conditions halt guidance; session pauses/stops/resumes;
a summary is generated; **the feature works in scripted demo mode with no live provider**; tests
pass; privacy disclosures and docs updated.

## 17. Risks & mitigations

- **Cost blowup** (realtime re-sends full context per turn) → hard caps, budget meter, Gemini-Live
  default, mini models, frame-on-demand not streaming.
- **Vision hallucination** → never advance on uncertainty; "never claim to see what isn't clearly
  visible" enforced as app logic; confidence ≠ certainty.
- **Physical-safety liability** (guiding hands-on work) → unplugged-only library + `DO_NOT_DIY` gate
  + monotonic escalation; agent cannot author steps.
- **Scope creep / demo risk** → Phase 1 is self-contained and paid-dependency-free; the live agent
  is explicitly post-hackathon.
- **Provider lock-in** → single `LiveAgentProvider` seam; scripted impl always present.

## 18. First task when this is picked up

Do **not** start with the live agent. Build Phase 1 (session model, state machine, plan builder,
`ScriptedAgentProvider`, API, tests) against the existing safe-action library, prove `DO_NOT_DIY`
cannot start and invalid transitions are rejected, then layer the UI (Phase 2) — all with **no paid
provider**. Only after that, and only with explicit approval for the paid dependency, wire a
`LiveAgentProvider`.
