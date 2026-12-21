"""The three allowed verdicts and their monotonic severity ordering.

Kept in a tiny leaf module so both :mod:`fixfirst.safety.registry` and
:mod:`fixfirst.safety.gates` can import it without a cycle.
"""

from __future__ import annotations

from enum import Enum


class Verdict(str, Enum):
    """The ONLY three verdicts the safety gate may emit (brief §10)."""

    SAFE_TO_TRY = "SAFE_TO_TRY"
    CHECK_FIRST = "CHECK_FIRST"
    DO_NOT_DIY = "DO_NOT_DIY"


# Higher = more severe. Evidence may only move a verdict UP this scale.
_SEVERITY: dict[Verdict, int] = {
    Verdict.SAFE_TO_TRY: 0,
    Verdict.CHECK_FIRST: 1,
    Verdict.DO_NOT_DIY: 2,
}


def severity(verdict: Verdict) -> int:
    """Numeric severity (0..2) for ordering/monotonicity checks."""
    return _SEVERITY[verdict]


def escalate(current: Verdict, candidate: Verdict) -> Verdict:
    """Return the more severe of two verdicts. Never lowers `current`."""
    return candidate if severity(candidate) > severity(current) else current
