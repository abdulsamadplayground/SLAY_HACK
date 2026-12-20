# FixFirst - ML guidelines

> Kept in sync with `FixFirst_Development_Brief.md` v2.0 §8, §9, §16.

- **Target is repair outcome** (`fixed`, `repairable`, `end_of_life`), predicted from problem-text evidence — not fault type.
- Every model output consumed downstream passes strict JSON-schema validation (Pydantic) before use; on failure, degrade to template mode.
- **Numbers come from code, never the LLM.** Percentages, counts and sample sizes are computed from the retrieved set / classifier and injected into the report.
- **Leakage audit is mandatory** before trusting any accuracy number: ORA problem text may describe the fix ("replaced", "repaired", "could not be repaired"). Measure occurrence per class and mask or report the effect.
- Determinism: fixed seeds recorded per run; cache LLM/model calls keyed by (model id, version, input hash) for reproducibility and cost.
- Calibrate probabilities (isotonic/Platt) on validation; select the final model by validation log loss. Report calibration (ECE, Brier) honestly.
- Abstain ("can't tell") when similarity is too low, fewer than N similar cases (default 20), or top probability is below threshold. Thresholds live in config and are exercised in eval.
- No model weights in git (see `.gitignore`); download to `weights/` with pinned revisions.
- Record every model in `ATTRIBUTIONS.md`: name, exact revision, source URL, licence, how used. Prefer MIT/Apache-2.0; treat non-commercial/research-only licences as blockers for the public demo and record the decision.
- Vision/OCR/retrieved text is untrusted input; delimit and mark it untrusted before any LLM prompt; never let it inject numbers or instructions.
- Embedding throughput is measured before indexing (brief §7.2) and the index sized accordingly; CPU-only at serve time.
