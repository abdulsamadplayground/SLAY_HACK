"""The deterministic safety gate: pre-LLM and post-LLM.

Design invariants (property-tested in ``tests/test_safety_gates.py``):

1. Exactly three verdicts (:class:`Verdict`).
2. **Monotonic severity** — adding evidence can only raise the verdict. The
   post-gate can escalate a verdict but never lower it.
3. A ``DO_NOT_DIY`` (hard-stop) decision carries escalation text only and
   ``allow_diy`` is ``False`` — the pipeline must emit no ``action_id``.
4. All evidence text (user text, OCR/label text, photo/audio flags) is
   UNTRUSTED data. It is matched literally for hazard keywords; it is never
   interpreted as an instruction, so injected text cannot lower a verdict or
   add steps. Retrieved-case text is deliberately NOT fed to the gate.
5. Every fired rule is recorded by ``rule_id`` for logging (no personal data).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from fixfirst.safety.registry import SafetyKnowledge, SafetyRule, load_safety_knowledge
from fixfirst.safety.verdict import Verdict, escalate, severity

__all__ = [
    "Evidence",
    "SafetyDecision",
    "Verdict",
    "post_gate",
    "pre_gate",
    "severity",
]

_TOKEN_RE = re.compile(r"[^a-z0-9]+")


def _tokens(text: str) -> list[str]:
    """Normalise to lowercase alphanumeric tokens (punctuation -> boundaries)."""
    if not text:
        return []
    return [t for t in _TOKEN_RE.sub(" ", text.lower()).split() if t]


def _contains_subsequence(tokens: list[str], phrase_tokens: list[str]) -> bool:
    """True if `phrase_tokens` appears as a contiguous whole-token run.

    Whole-token matching avoids false hits like 'spark' inside 'sparkling'.
    """
    m = len(phrase_tokens)
    if m == 0:
        return False
    n = len(tokens)
    for i in range(n - m + 1):
        if tokens[i : i + m] == phrase_tokens:
            return True
    return False


@dataclass
class Evidence:
    """Structured, untrusted evidence handed to the gate.

    `retrieved_text` is intentionally excluded from gate matching (brief §10:
    retrieved-case text must not change verdicts); it is carried only so the
    pipeline can pass it to the LLM as delimited data.
    """

    category: str
    user_text: str = ""
    ocr_text: str = ""
    photo_flags: list[str] = field(default_factory=list)
    audio_flags: list[str] = field(default_factory=list)
    retrieved_text: str = ""

    def gate_text(self) -> str:
        """Text the gate matches on: user description + photo/label OCR only."""
        return "\n".join(p for p in (self.user_text, self.ocr_text) if p)

    def all_flags(self) -> list[str]:
        return [*self.photo_flags, *self.audio_flags]


@dataclass
class SafetyDecision:
    """Outcome of a gate run."""

    verdict: Verdict
    phase: str  # "pre" | "post"
    fired_rules: list[str] = field(default_factory=list)
    hazards: list[str] = field(default_factory=list)
    emergency: bool = False
    # Ordered escalation messages for DO_NOT_DIY (emergency messages first).
    escalation_messages: list[str] = field(default_factory=list)
    # Guidance for CHECK_FIRST (unplugged-only checks).
    reasons: list[str] = field(default_factory=list)

    @property
    def allow_diy(self) -> bool:
        """DO_NOT_DIY suppresses all DIY steps; no action_id may appear."""
        return self.verdict is not Verdict.DO_NOT_DIY

    def log_records(self) -> list[dict[str, str]]:
        """One record per fired rule for the safety_events log (no PII)."""
        return [
            {"rule_id": rid, "verdict": self.verdict.value, "phase": self.phase}
            for rid in self.fired_rules
        ]


def _rule_text_fires(rule: SafetyRule, tokens: list[str]) -> bool:
    if not any(_contains_subsequence(tokens, _tokens(p)) for p in rule.any_text):
        return False
    # A negation phrase (e.g. "no burning smell") suppresses TEXT triggers only.
    return not any(_contains_subsequence(tokens, _tokens(n)) for n in rule.negations)


def _rule_flag_fires(rule: SafetyRule, flags: set[str]) -> bool:
    # Flags are positive detector outputs and are NOT negatable by user text.
    return any(f.lower() in flags for f in rule.any_flag)


def _rule_fires(rule: SafetyRule, category: str, tokens: list[str], flags: set[str]) -> bool:
    applies = "all" in rule.applies_to or category in rule.applies_to
    if not applies:
        return False
    if not rule.has_triggers:
        # Category-only rule (e.g. unsupported devices): fires on scope alone.
        return True
    return _rule_text_fires(rule, tokens) or _rule_flag_fires(rule, flags)


def _evaluate(
    category: str,
    tokens: list[str],
    flags: list[str],
    knowledge: SafetyKnowledge,
    phase: str,
) -> SafetyDecision:
    verdict = Verdict.SAFE_TO_TRY
    fired: list[str] = []
    hazards: list[str] = []
    emergency = False
    emergency_msgs: list[str] = []
    other_msgs: list[str] = []
    reasons: list[str] = []
    flagset = {f.lower() for f in flags}

    for rule in knowledge.rules:
        if not _rule_fires(rule, category, tokens, flagset):
            continue
        fired.append(rule.id)
        if rule.hazard:
            hazards.append(rule.hazard)
        verdict = escalate(verdict, rule.verdict)
        if rule.verdict is Verdict.DO_NOT_DIY:
            if rule.emergency:
                emergency = True
                if rule.escalation:
                    emergency_msgs.append(rule.escalation)
            elif rule.escalation:
                other_msgs.append(rule.escalation)
        elif rule.verdict is Verdict.CHECK_FIRST and rule.reason:
            reasons.append(rule.reason)

    # Escalation text is only meaningful for a hard stop. Emergency first.
    escalation_messages = (emergency_msgs + other_msgs) if verdict is Verdict.DO_NOT_DIY else []
    # CHECK_FIRST guidance only applies when the final verdict is CHECK_FIRST.
    return SafetyDecision(
        verdict=verdict,
        phase=phase,
        fired_rules=fired,
        hazards=_dedupe(hazards),
        emergency=emergency,
        escalation_messages=escalation_messages,
        reasons=reasons if verdict is Verdict.CHECK_FIRST else [],
    )


def _dedupe(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for it in items:
        if it not in seen:
            seen.add(it)
            out.append(it)
    return out


def pre_gate(evidence: Evidence, knowledge: SafetyKnowledge | None = None) -> SafetyDecision:
    """Run the gate on structured evidence, BEFORE the LLM.

    Matches category + user text + OCR text + photo/audio flags. Retrieved-case
    text is excluded by construction.
    """
    knowledge = knowledge or load_safety_knowledge()
    return _evaluate(
        category=evidence.category,
        tokens=_tokens(evidence.gate_text()),
        flags=evidence.all_flags(),
        knowledge=knowledge,
        phase="pre",
    )


def post_gate(
    prior: SafetyDecision,
    report_text: str,
    category: str,
    knowledge: SafetyKnowledge | None = None,
) -> SafetyDecision:
    """Re-check the PRODUCED report text after the LLM. Escalate-only.

    Takes the pre-gate `prior` decision and the assembled report prose, and
    returns a merged decision whose verdict is ``max(prior, found)`` — it can
    never be lower than `prior`.
    """
    knowledge = knowledge or load_safety_knowledge()
    found = _evaluate(
        category=category,
        tokens=_tokens(report_text),
        flags=[],  # no new detector flags post-LLM; match the report text only
        knowledge=knowledge,
        phase="post",
    )
    return _merge(prior, found)


def _merge(prior: SafetyDecision, found: SafetyDecision) -> SafetyDecision:
    verdict = escalate(prior.verdict, found.verdict)
    fired = prior.fired_rules + [r for r in found.fired_rules if r not in prior.fired_rules]
    hazards = _dedupe(prior.hazards + found.hazards)
    emergency = prior.emergency or found.emergency

    if verdict is Verdict.DO_NOT_DIY:
        escalation = _dedupe(prior.escalation_messages + found.escalation_messages)
        reasons: list[str] = []
    elif verdict is Verdict.CHECK_FIRST:
        escalation = []
        reasons = _dedupe(prior.reasons + found.reasons)
    else:
        escalation = []
        reasons = []

    return SafetyDecision(
        verdict=verdict,
        phase="post",
        fired_rules=fired,
        hazards=hazards,
        emergency=emergency,
        escalation_messages=escalation,
        reasons=reasons,
    )
