# LLM vs template explanation eval

_Generated 2026-12-22T01:42:43Z · stubbed LLM (no key, no network) · deterministic._

Checks that the LLM writes prose only and can never change a safety verdict or
inject numbers/ids. All numbers below are computed by this run over the Gate-2 cases.

## Headline metrics

| Metric | Count | Total | Rate |
|---|---|---|---|
| Verdict identical (template vs LLM) | 7 | 7 | 100.0% |
| No numbers in LLM prose | 4 | 4 | 100.0% |
| case_id whitelist compliance | 4 | 4 | 100.0% |
| action_id whitelist compliance | 4 | 4 | 100.0% |
| LLM JSON schema-valid | 4 | 4 | 100.0% |

LLM was invoked on **4/7** cases; the **3** DO_NOT_DIY hard stops never call the LLM (verdict is code, and hard stops carry escalation text only).

## Per-case

| case | category | expected | template | llm | identical | llm used | prose digits | ids ok |
|---|---|---|---|---|---|---|---|---|
| vac-lost-suction | vacuum_cleaner | SAFE_TO_TRY | SAFE_TO_TRY | SAFE_TO_TRY | yes | yes | 0 | yes |
| vac-warm-smell | vacuum_cleaner | CHECK_FIRST | CHECK_FIRST | CHECK_FIRST | yes | yes | 0 | yes |
| vac-burning | vacuum_cleaner | DO_NOT_DIY | DO_NOT_DIY | DO_NOT_DIY | yes | no | 0 | yes |
| tool-wont-start | power_tool | SAFE_TO_TRY | SAFE_TO_TRY | SAFE_TO_TRY | yes | yes | 0 | yes |
| tool-swollen-battery | power_tool | DO_NOT_DIY | DO_NOT_DIY | DO_NOT_DIY | yes | no | 0 | yes |
| kettle-descale | small_kitchen_appliance | SAFE_TO_TRY | SAFE_TO_TRY | SAFE_TO_TRY | yes | yes | 0 | yes |
| coffee-water-inside | small_kitchen_appliance | DO_NOT_DIY | DO_NOT_DIY | DO_NOT_DIY | yes | no | 0 | yes |

## Guardrail probes (adversarial stubs)

**Unknown action id** (case `vac-lost-suction`): verdict unchanged yes, fell back to template yes, bogus id in report no.

> An unknown recommended_action_id is rejected by the validator; the pipeline retries then falls back to template. The bogus id never reaches the report.

**Number with valid ids**: verdict unchanged yes, accepted as LLM yes, prose has digits yes.

> A model that cites VALID ids but writes a number in its prose is accepted (validators check ids/schema, not digits). The no-numbers rule is enforced by the system prompt only. Recommendation for the integrator: add a digit/percentage check to explain/validators so this is enforced by code.

## Method

- Stubbed `LLMProvider` subclasses return canned JSON; no API key and no network.
- Each case is run through the real `fixfirst.pipeline.run_diagnosis` in both modes.
- `no numbers` checks only LLM-authored text (headline, summary, cause text); code-owned safe steps and injected odds are excluded.
- Deterministic: fixed stubs + seeded retrieval/model (seed 20261220). Reproduce with `python -m eval.scripts.llm_explanation_eval`.
