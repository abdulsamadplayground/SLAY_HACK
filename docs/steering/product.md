# FixFirst - product steering

> Source of truth: `FixFirst_Development_Brief.md` v2.0. This file is kept in sync with it; the brief wins on any conflict.

**What:** A person has a faulty everyday device. They describe the problem in text and may add photos and a short audio clip. FixFirst converts all evidence into a structured description, **retrieves similar real repair cases** from the Open Repair Alliance (ORA) dataset, **estimates the likely repair outcome** with calibrated probabilities, runs a **deterministic safety gate**, and returns a diagnosis report with an interactive Evidence Explorer, safe next steps, and real-world help options.

**The differentiator is justifiability.** Most similar projects send a photo to one LLM and print the answer. FixFirst grounds every claim in real repair records and reports measured accuracy on a held-out test set, with honest limitations. One-line pitch: "Tested on hundreds of thousands of real community repairs: what's probably wrong, how likely a fix is, whether it's safe to try, and who can help."

**Prediction target:** repair **outcome** (`fixed`, `repairable`, `end_of_life`), NOT fault type. Fault-type labels do not exist at scale in ORA.

## Scope

| Tier | Categories |
|---|---|
| Deep support | `vacuum_cleaner`, `power_tool`, `small_kitchen_appliance` (coffee maker, kettle, etc.) — final list set at Gate 1 |
| Optional deep | `lamp`; `washing_machine` only if Gate 1 row counts allow |
| Generic | any other electrical/electronic item, labelled lower confidence |
| Unsupported | vehicles, industrial, gas, non-electrical — show "not supported" + professional route, never diagnose |

**Roles:** user (diagnose, get next steps, share passport — full Must flow, anonymous by default); technician (thin, clearly-labelled demo — Should); admin (read-only dashboard — Should). All technician/admin data in the public demo is seeded or fake and must be labelled as such everywhere.

## Priorities (MoSCoW — per brief §4.2)

**Must:** ORA ingestion + cleaning; retrieval of similar cases; calibrated outcome prediction; abstain ("can't tell") logic; deterministic safety gate (3 verdicts, pre + post); LLM explanation constrained to retrieved evidence with a no-LLM template fallback; web app (intake text/photo/audio, report, Evidence Explorer, safe next steps); basic photo + audio evidence extraction; diagnosis passport (shareable view + printable PDF); real-help links; evaluation harness with published results; public deployment; README + attributions + submission assets.

**Should:** OpenStreetMap nearby listings; clarifying-question loop; annotated photo overlay; thin technician portal; read-only admin dashboard; repair-or-replace framing.

**Could:** one interactive 3D model; CLAP audio classification; brand/model OCR; multilingual retrieval.

**Won't:** payments; real credential verification; generative video; native mobile apps; vehicles; real booking integrations; fine-tuning large models.

## Hackathon (SLAY HACKS 2026, Devpost)

Judging: innovation 25%, technical implementation 25%, real-world impact 20%, AI integration + responsible use 15%, UX + presentation 15%. Hard deadline 25 Dec 2026 22:00 GMT; **target submission end of 24 Dec**, 25 Dec is buffer only. Disclose all limitations and dependencies accurately; misrepresenting functionality risks disqualification.

## Non-negotiable principles

- Retrieval + prediction over real records first; the LLM only explains, constrained to retrieved cases. Numbers come from code, never the LLM.
- Safety gates are deterministic code, run before and after the LLM; verdicts are exactly `SAFE_TO_TRY`, `CHECK_FIRST`, `DO_NOT_DIY`; severity is monotonic (can only escalate).
- The system must be allowed to abstain and still be useful.
- Photo/audio are evidence converters, never fault oracles; large-scale accuracy is evaluated only on ORA text; photo/audio get a small own-recorded sanity set only.
- Text in photos, manuals and user input is untrusted (prompt-injection defence).
- The app must work with no LLM (template mode) and with no photo/audio.
- Evaluation is a first-class deliverable, with bootstrap CIs and honest failure analysis.
- Never invent data or metrics; every number traces to code or an eval file.
- Everything open/free where possible; every model/dataset/asset licence recorded in `ATTRIBUTIONS.md`.
