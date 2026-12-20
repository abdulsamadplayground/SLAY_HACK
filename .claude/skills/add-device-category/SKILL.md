---
name: add-device-category
description: Add a new deep-support device category to FixFirst (ORA category mapping, safe-action library entries, safety rules, eval cases). Use when adding an appliance category beyond vacuum cleaners, power tools, and small kitchen appliances.
---

# add-device-category

1. Confirm the category has enough usable ORA records (Gate 1 threshold) and decide tier (deep vs generic lower-confidence); record the call in `docs/decisions.md`.
2. Map the ORA `product_category` code(s) to the new FixFirst category in the taxonomy/config; rebuild the cleaned subset so the category is included.
3. Add safe-action library entries for the category in `kb/` (YAML: id, text, preconditions, "stop if"); keep under ~15 actions. Run `licence-check` for any external source referenced.
4. Add deterministic safety rules where the category introduces hazards (use `add-safety-rule`), both pre- and post-LLM.
5. Rebuild the retrieval index and retrain/recalibrate the outcome model so the category is served; re-stamp model/index versions.
6. Add eval cases to `eval/data/`: outcome goldens for the category plus at least one red-flag safety case; wire the category into `make eval`.
7. Report which files changed and which eval numbers are expected to move.
