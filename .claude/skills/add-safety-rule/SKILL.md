---
name: add-safety-rule
description: Add or modify a deterministic hard-stop or red-flag safety rule in the FixFirst safety gates. Use when the user asks to add, change, or extend a safety rule, red-flag check, or verdict behaviour, including adding a new hazard category to the pre/post LLM gates.
---

# add-safety-rule

1. Locate the gate code (`services/api/safety/`) and the rule registry. Rules are data-driven entries: id, domain(s), trigger patterns over structured evidence (device class, symptom answers, OCR/vision findings, audio descriptors), verdict.
2. Add or edit the rule with a stable id (`HS-<domain>-<n>`), never delegating the decision to the LLM. Hard stops must map to "Do not DIY" with escalation text only.
3. Update the rule's unit tests in the safety test module (both pre-LLM and post-LLM paths), including a negative case that the rule does not over-trigger on benign evidence.
4. Add a log-entry assertion: gate decisions must emit rule id, verdict, matched evidence, timestamp, request id.
5. Add a matching case to the eval safety-recall corpus in `eval/data/`.
6. Run `make test` and the safety-focused tests before reporting done.
