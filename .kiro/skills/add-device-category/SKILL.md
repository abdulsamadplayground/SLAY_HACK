---
name: add-device-category
description: Add a new deep-support device category to FixFirst (knowledge base entries, symptom questions, safety rules, diagram/3D asset slot, eval cases). Use when adding a new appliance or vehicle fault category beyond washing machines, car diagnostics, and power tools.
---

# add-device-category

1. Decide tier: deep support vs generic low-confidence; record the call in `docs/decisions.md`.
2. Create `kb/<category>/` with source documents, curated symptom-cause mappings, and per-source licence notes; run the licence-check skill for each source and 3D/asset used.
3. Add the category to the device taxonomy used by identification (label OCR keywords, class metadata).
4. Add symptom questions (branching, at most ~8 per flow) and deterministic safety rules where the category introduces hazards (use add-safety-rule).
5. Register a diagram/three.js asset slot: `apps/web` visual config entry plus `docs/` reference to the asset's licence in ATTRIBUTIONS.md.
6. Add eval cases to `eval/data/` (diagnosis goldens + at least one red-flag safety case) and wire the category into the retrieval index build.
7. Report which files changed and which eval numbers are expected to move.
