"""S13 Live Guided Repair (additive).

A repair *session* walks a user through a diagnosis report's already-approved
safe actions, one at a time, governed by a server-side state machine. The
application — never the model — advances state. Deterministic S4 safety is
consumed as a snapshot and never recomputed or relaxed here.

The whole feature works in *scripted* mode with no LLM and no network, which is
the demo path, the offline path, and what the test-suite runs against. See
``docs/specs/s13-live-guided-repair/spec.md``.
"""

from __future__ import annotations

from fixfirst.repair.models import (
    AgentTurn,
    RepairEvent,
    RepairEventType,
    RepairSession,
    RepairState,
    RepairStep,
)
from fixfirst.repair.plan import RepairPlanBuilder
from fixfirst.repair.service import EligibilityError, RepairSessionService, get_service
from fixfirst.repair.store import InMemorySessionStore

__all__ = [
    "AgentTurn",
    "EligibilityError",
    "InMemorySessionStore",
    "RepairEvent",
    "RepairEventType",
    "RepairPlanBuilder",
    "RepairSession",
    "RepairSessionService",
    "RepairState",
    "RepairStep",
    "get_service",
]
