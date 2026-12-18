# Goal

Implement the deterministic pre/post safety gates: a rule registry over structured evidence, hard stops mapped to "Do not DIY" with escalation-only output, verdicts limited to the three approved values, gate-decision logging (rule id, verdict, matched evidence, request id), and full unit-test coverage including negative cases. Any rule change ships with tests (enforced by hooks and pre-commit).
