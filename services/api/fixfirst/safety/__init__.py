"""Deterministic safety gate (brief §10).

Public surface:

- :class:`~fixfirst.safety.gates.Verdict` — the three allowed verdicts.
- :class:`~fixfirst.safety.gates.Evidence` — structured, untrusted evidence.
- :class:`~fixfirst.safety.gates.SafetyDecision` — a gate outcome.
- :func:`~fixfirst.safety.gates.pre_gate` / :func:`~fixfirst.safety.gates.post_gate`.
- :func:`~fixfirst.safety.registry.load_safety_knowledge`.

The LLM is never consulted here. Severity is monotonic: evidence can only
escalate a verdict, never lower it.
"""

from fixfirst.safety.gates import (
    Evidence,
    SafetyDecision,
    Verdict,
    post_gate,
    pre_gate,
    severity,
)
from fixfirst.safety.registry import SafeAction, SafetyKnowledge, SafetyRule, load_safety_knowledge

__all__ = [
    "Evidence",
    "SafeAction",
    "SafetyDecision",
    "SafetyKnowledge",
    "SafetyRule",
    "Verdict",
    "load_safety_knowledge",
    "post_gate",
    "pre_gate",
    "severity",
]
