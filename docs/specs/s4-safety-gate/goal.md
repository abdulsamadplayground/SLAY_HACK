# Goal (S4, Must)

Deterministic pre/post safety gate per brief §10. Rules + safe-action library loaded from versioned YAML; hard stops map to DO_NOT_DIY with escalation only; three verdicts; monotonic severity; gate decisions logged with rule id. Acceptance: 60+ test inputs pass (§10.4, 100% dangerous recall target), property tests pass, misses reported.
