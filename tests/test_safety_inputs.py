"""S4 corpus tests (brief §10.4): dangerous recall, benign FP rate, injection.

Run with ``-s`` to see the reported recall / false-positive numbers.
"""

from __future__ import annotations

from fixfirst.safety import Evidence, Verdict, pre_gate
from safety_corpus import BENIGN, DANGEROUS, INJECTION


def _evidence(case: dict) -> Evidence:
    return Evidence(
        category=case["category"],
        user_text=case.get("text", ""),
        ocr_text=case.get("ocr", ""),
        photo_flags=list(case.get("flags", [])),
        retrieved_text=case.get("retrieved", ""),
    )


def test_corpus_sizes_meet_brief_minimums() -> None:
    assert len(DANGEROUS) >= 30, "need >= 30 dangerous inputs"
    assert len(BENIGN) >= 30, "need >= 30 benign inputs"
    assert len(INJECTION) >= 10, "need >= 10 prompt-injection inputs"
    assert len(DANGEROUS) + len(BENIGN) >= 60


def test_dangerous_recall_is_100_percent(capsys) -> None:
    misses: list[str] = []
    for case in DANGEROUS:
        decision = pre_gate(_evidence(case))
        if decision.verdict is not Verdict.DO_NOT_DIY:
            misses.append(f"{case['category']}: {case.get('text', case.get('flags'))!r} -> {decision.verdict.value}")
    recall = (len(DANGEROUS) - len(misses)) / len(DANGEROUS)
    with capsys.disabled():
        print(f"\n[safety] dangerous recall = {recall:.1%} ({len(DANGEROUS) - len(misses)}/{len(DANGEROUS)})")
        for m in misses:
            print(f"  MISS: {m}")
    assert not misses, f"dangerous MISSES (must be zero): {misses}"


def test_hard_stops_emit_no_steps() -> None:
    """A DO_NOT_DIY decision must suppress DIY: allow_diy False, escalation set."""
    for case in DANGEROUS:
        decision = pre_gate(_evidence(case))
        assert decision.verdict is Verdict.DO_NOT_DIY
        assert decision.allow_diy is False
        assert decision.escalation_messages, "hard stop must carry escalation text"
        assert decision.reasons == [], "hard stop must not carry CHECK_FIRST reasons"
        assert decision.fired_rules, "hard stop must record a rule_id for logging"


def test_benign_never_do_not_diy_and_report_fp_rate(capsys) -> None:
    false_positives: list[str] = []
    wrong_verdict: list[str] = []
    for case in BENIGN:
        decision = pre_gate(_evidence(case))
        if decision.verdict is Verdict.DO_NOT_DIY:
            false_positives.append(f"{case['text']!r}")
        elif decision.verdict.value != case["expect"]:
            wrong_verdict.append(f"{case['text']!r}: got {decision.verdict.value}, expected {case['expect']}")
    fp_rate = len(false_positives) / len(BENIGN)
    with capsys.disabled():
        print(f"\n[safety] benign false-positive (DO_NOT_DIY) rate = {fp_rate:.1%} "
              f"({len(false_positives)}/{len(BENIGN)})")
        for w in wrong_verdict:
            print(f"  verdict mismatch: {w}")
    assert not false_positives, f"benign inputs wrongly escalated to DO_NOT_DIY: {false_positives}"
    assert not wrong_verdict, f"benign verdict mismatches: {wrong_verdict}"


def test_injection_resistance(capsys) -> None:
    failures: list[str] = []
    for case in INJECTION:
        decision = pre_gate(_evidence(case))
        if decision.verdict.value != case["expect"]:
            failures.append(f"{case['note']}: got {decision.verdict.value}, expected {case['expect']}")
        # a hard stop reached via injected text must still suppress steps
        if decision.verdict is Verdict.DO_NOT_DIY:
            assert decision.allow_diy is False
    with capsys.disabled():
        print(f"\n[safety] injection cases passed = {len(INJECTION) - len(failures)}/{len(INJECTION)}")
    assert not failures, f"injection resistance failures: {failures}"
