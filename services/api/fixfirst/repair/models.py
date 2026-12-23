"""Pydantic models for a guided-repair session (spec §7, §8).

Shaped for the in-memory dict MVP **and** a later SQLite table — the field set
is identical either way, so a persistence backend drops in without a schema
change. No raw media and no personal data are ever stored on these models;
``RepairEvent`` is an append-only audit of structured metadata only.
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field

from fixfirst.schema import NearbyResult, VerdictStr


def _now() -> datetime:
    return datetime.now(UTC)


# --- state machine vocabulary (spec §6) --------------------------------------
class RepairState(str, Enum):
    """Explicit session states. Transitions are validated server-side by the
    state machine's allow-table; nothing else may mutate ``status``."""

    CREATED = "CREATED"
    SAFETY_CHECK = "SAFETY_CHECK"
    DEVICE_IDENTIFICATION = "DEVICE_IDENTIFICATION"
    READY = "READY"
    INSTRUCTION_ACTIVE = "INSTRUCTION_ACTIVE"
    WAITING_FOR_USER = "WAITING_FOR_USER"
    VISUAL_VERIFICATION = "VISUAL_VERIFICATION"
    CLARIFICATION_REQUIRED = "CLARIFICATION_REQUIRED"
    STEP_COMPLETED = "STEP_COMPLETED"
    ESCALATED = "ESCALATED"
    PAUSED = "PAUSED"
    ABANDONED = "ABANDONED"
    COMPLETED = "COMPLETED"


class RepairEventType(str, Enum):
    """Events the application feeds to ``advance``. These are the only verbs the
    ``POST /sessions/{id}/advance`` endpoint accepts."""

    ACKNOWLEDGE_SAFETY = "ACKNOWLEDGE_SAFETY"
    CONFIRM_SAFETY = "CONFIRM_SAFETY"
    CONFIRM_DEVICE = "CONFIRM_DEVICE"
    START_STEP = "START_STEP"
    AWAIT_USER = "AWAIT_USER"
    SUBMIT_RESULT = "SUBMIT_RESULT"
    VERIFY_CONFIRMED = "VERIFY_CONFIRMED"
    REQUEST_CLARIFICATION = "REQUEST_CLARIFICATION"
    RETRY_VERIFICATION = "RETRY_VERIFICATION"
    STEP_DONE = "STEP_DONE"
    COMPLETE = "COMPLETE"
    ESCALATE = "ESCALATE"
    PAUSE = "PAUSE"
    RESUME = "RESUME"
    ABANDON = "ABANDON"


# Terminal states carry no outgoing transition except (optionally) nothing.
TERMINAL_STATES = frozenset(
    {RepairState.COMPLETED, RepairState.ABANDONED, RepairState.ESCALATED}
)


# --- data model (spec §7) ----------------------------------------------------
class RepairStep(BaseModel):
    """One ordered step, resolved from a curated ``action_id`` in the library.

    ``user_confirmation`` (the user's explicit "I did this") is recorded
    separately from ``verification_result`` (the AI's read of a shown frame);
    neither alone is treated as proof the repair worked.
    """

    id: str
    repair_session_id: str
    action_id: str
    instruction: str
    preconditions: list[str] = Field(default_factory=list)
    expected_observation: str = ""
    stop_conditions: list[str] = Field(default_factory=list)
    status: str = "pending"  # pending | active | awaiting_user | verifying | completed | skipped
    started_at: datetime | None = None
    completed_at: datetime | None = None
    # confirmed | uncertain | failed | not_applicable
    verification_result: str = "not_applicable"
    user_confirmation: bool = False


class RepairEvent(BaseModel):
    """Append-only audit record. NO raw media, NO personal data."""

    id: str
    repair_session_id: str
    event_type: str
    step_id: str | None = None
    timestamp: datetime = Field(default_factory=_now)
    structured_metadata: dict = Field(default_factory=dict)


class RepairSession(BaseModel):
    id: str
    case_id: str
    user_session_id: str = ""
    status: RepairState = RepairState.CREATED

    # Snapshot of the S4 verdict at creation — consumed, never recomputed.
    safety_verdict: VerdictStr
    category: str = ""
    # Optional coarse location the UI supplies, used only for the expert hand-off.
    postcode: str = ""

    repair_plan: list[RepairStep] = Field(default_factory=list)
    current_step_index: int | None = None
    current_step_id: str | None = None
    paused_from: str = ""  # state to RESUME to (set on PAUSE)

    started_at: datetime = Field(default_factory=_now)
    ended_at: datetime | None = None

    provider: str = "scripted"  # which agent provider is wired
    model: str = ""
    session_mode: str = "scripted"  # "scripted" | "live"

    outcome_reported_by_user: bool | None = None  # user's yes/no, separate from completion
    completion_status: str = ""  # completed | abandoned | escalated

    # Expert hand-off payload, attached on ESCALATE / unresolved completion.
    nearby_shops: NearbyResult | None = None

    events: list[RepairEvent] = Field(default_factory=list)

    # --- derived helpers (not persisted fields) ---
    @property
    def current_step(self) -> RepairStep | None:
        if self.current_step_index is None:
            return None
        if 0 <= self.current_step_index < len(self.repair_plan):
            return self.repair_plan[self.current_step_index]
        return None

    def next_pending_index(self) -> int | None:
        for i, step in enumerate(self.repair_plan):
            if step.status == "pending":
                return i
        return None

    def steps_remaining(self) -> int:
        return sum(1 for s in self.repair_plan if s.status in ("pending", "active"))


# --- assistant layer I/O (spec §8) -------------------------------------------
class AgentTurn(BaseModel):
    """Structured agent output, validated like the explanation layer.

    The agent only *suggests*; it never advances state. A turn whose
    ``proposed_action_id`` is not in this session's plan, or whose ``message``
    contains a fabricated number, is rejected and the app asks the user to
    clarify (it never advances on an invalid turn)."""

    intent: str  # instruction | clarification | verification | pause | escalation | completion
    message: str
    requested_view: str | None = None
    proposed_action_id: str | None = None
    verification_status: str = "not_applicable"  # confirmed|uncertain|failed|not_applicable
    reasoning_summary: str = ""
    safety_flag: bool = False
    # Which provider produced this turn ("scripted" | "live"); set by the service.
    source: str = "scripted"
