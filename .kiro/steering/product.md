---
inclusion: always
---

# FixFirst - product steering

**What:** A user records an audio clip and uploads photos of a faulty everyday device. An open-model AI pipeline analyses the evidence, returns a ranked diagnosis with honest confidence and a safety verdict, builds an interactive explanation (annotated photo overlay, exploded diagram, three.js viewer), gives safe next steps, and can hand a "diagnosis passport" to nearby technicians.

**Scope:** Deep support for washing machines; car warning lights, noises and leaks (diagnostics only); cordless drills/power tools. Generic lower-confidence support for other kitchen appliances.

**Roles:** user (reports fault, receives diagnosis), technician (receives passport, updates outcome), admin (curates knowledge base, monitors accuracy/safety metrics).

**Hackathon:** SLAY HACKS 2026 (Devpost, global online). Judging: innovation 25%, technical implementation 25%, real-world impact 20%, AI integration and responsible use 15%, UX and presentation 15%. Deadline assumed 25 Dec 2026 22:00 GMT (listing is inconsistent; confirm on Devpost).

## Priorities (MoSCoW)

**Must:** photo + symptom-question diagnosis path; deterministic safety gates (pre and post LLM); ranked causes with confidence and cited evidence; "I can't tell" behaviour; label OCR device identification; curated knowledge base retrieval; technician passport handoff (seeded, clearly labelled fake); evaluation metrics (top-1/top-3, safety-gate recall, calibration) vs a plain-chatbot baseline.

**Should:** audio symptom extraction (sound type, periodicity, frequency band) if the feasibility test passes; annotated photo overlay + exploded diagram; three.js viewer for one or two device models; outcome loop (technician confirms/corrects diagnosis); admin accuracy dashboard.

**Could:** more device categories; multilingual OCR; repair-vs-replace cost estimates.

**Won't:** repair instructions for hard-stop hazards (mains electricity, gas, brakes, steering, airbags, fuel, hybrid/EV high voltage, swollen batteries, fire/smoke); generative video of mechanics; real technician payments or real personal data.

## Non-negotiable principles

- Audio is a symptom extractor, not a fault oracle. Its feasibility must be validated early (spec: audio-feasibility-and-capture); photo + questions is the guaranteed core path.
- Safety gates are deterministic code, run before and after the LLM. Verdicts are exactly: "Safe to try", "Check before proceeding", "Do not DIY". Hard stops always end in "Do not DIY" with escalation guidance, never steps.
- The model must be allowed to say "I can't tell" and still be useful (evidence summary + what to capture next).
- Text inside photos, manuals and user input is untrusted data (prompt-injection defence).
- Privacy: consent before recording, EXIF stripped, retention limits, coarse location only until a technician match is accepted.
- Demo technician data is seeded and labelled as fake.
- Evaluation is a first-class deliverable, including baseline vs chatbot, photo/audio/both ablation, and honest failure analysis.
- Everything open-source or free where possible; every model, dataset and 3D asset licence recorded in ATTRIBUTIONS.md.
