"""The repair-session state machine (spec §6).

Exactly one entry point — :func:`advance` — mutates ``session.status``, and it
does so only through an explicit allow-table. Any (state, event) pair not in the
table raises :class:`InvalidTransition` (the route maps it to HTTP 409). The
model never calls this; its output is only ever an *input* to the application's
decision to call it.

Safety invariants enforced here (not by the LLM):
- A step completes only when the user has confirmed it AND the AI verification
  is not uncertain/failed — so uncertainty can never advance the session
  (spec invariants #5, #6).
- Severity is monotonic: the snapshot verdict is never relaxed; only ESCALATE
  raises a session out of the DIY flow.
- ``PAUSE``/``ABANDON`` are allowed from any non-terminal state; ``RESUME``
  returns to the pre-pause state.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import UTC, datetime

from fixfirst.repair.models import (
    TERMINAL_STATES,
    RepairEvent,
    RepairEventType,
    RepairSession,
    RepairState,
)

E = RepairEventType
S = RepairState


class InvalidTransition(Exception):
    """A (state, event) pair that the allow-table does not permit."""

    def __init__(self, state: RepairState, event: RepairEventType, detail: str = "") -> None:
        self.state = state
        self.event = event
        msg = f"invalid transition: {event.value} not allowed from {state.value}"
        if detail:
            msg = f"{msg} ({detail})"
        super().__init__(msg)


# --- core allow-table: (state, event) -> next state --------------------------
# Only the "linear"/verification transitions live here. PAUSE/RESUME/ABANDON and
# ESCALATE are handled generically below because they apply broadly.
_ALLOW: dict[tuple[RepairState, RepairEventType], RepairState] = {
    (S.CREATED, E.ACKNOWLEDGE_SAFETY): S.SAFETY_CHECK,
    (S.SAFETY_CHECK, E.CONFIRM_SAFETY): S.DEVICE_IDENTIFICATION,
    (S.DEVICE_IDENTIFICATION, E.CONFIRM_DEVICE): S.READY,
    (S.READY, E.START_STEP): S.INSTRUCTION_ACTIVE,
    (S.INSTRUCTION_ACTIVE, E.AWAIT_USER): S.WAITING_FOR_USER,
    (S.WAITING_FOR_USER, E.SUBMIT_RESULT): S.VISUAL_VERIFICATION,
    (S.VISUAL_VERIFICATION, E.VERIFY_CONFIRMED): S.STEP_COMPLETED,
    (S.VISUAL_VERIFICATION, E.REQUEST_CLARIFICATION): S.CLARIFICATION_REQUIRED,
    (S.CLARIFICATION_REQUIRED, E.RETRY_VERIFICATION): S.VISUAL_VERIFICATION,
    (S.STEP_COMPLETED, E.STEP_DONE): S.READY,
    (S.READY, E.COMPLETE): S.COMPLETED,
}

# States from which an escalation is meaningful (an "active" DIY flow).
_ESCALATABLE = frozenset(
    {
        S.SAFETY_CHECK,
        S.DEVICE_IDENTIFICATION,
        S.READY,
        S.INSTRUCTION_ACTIVE,
        S.WAITING_FOR_USER,
        S.VISUAL_VERIFICATION,
        S.CLARIFICATION_REQUIRED,
        S.STEP_COMPLETED,
        S.PAUSED,
    }
)


def _record(session: RepairSession, event: RepairEventType, **meta: object) -> None:
    session.events.append(
        RepairEvent(
            id=uuid.uuid4().hex,
            repair_session_id=session.id,
            event_type=event.value,
            step_id=session.current_step_id,
            structured_metadata={str(k): v for k, v in meta.items()},
        )
    )


def _can_complete_step(session: RepairSession) -> tuple[bool, str]:
    """A step may be marked complete only with the user's explicit confirmation
    and no AI-flagged uncertainty/failure. This is the invariant that stops an
    uncertain verification from ever advancing the session."""
    step = session.current_step
    if step is None:
        return False, "no active step"
    if step.verification_result in ("uncertain", "failed"):
        return False, f"verification is {step.verification_result}; clarify or escalate"
    if not step.user_confirmation:
        return False, "user has not confirmed the step is done"
    return True, ""


# --- effect handlers run AFTER a transition is deemed legal ------------------
def _on_start_step(session: RepairSession) -> None:
    idx = session.next_pending_index()
    if idx is None:
        # Guarded in advance(); defensive.
        raise InvalidTransition(session.status, E.START_STEP, "no pending steps left")
    session.current_step_index = idx
    step = session.repair_plan[idx]
    step.status = "active"
    step.started_at = datetime.now(UTC)
    session.current_step_id = step.id


def _on_await_user(session: RepairSession) -> None:
    step = session.current_step
    if step is not None:
        step.status = "awaiting_user"


def _on_submit_result(session: RepairSession) -> None:
    # The user telling us they performed the step is their explicit confirmation,
    # recorded separately from any AI verification of a shown frame.
    step = session.current_step
    if step is not None:
        step.status = "verifying"
        step.user_confirmation = True


def _on_step_done(session: RepairSession) -> None:
    step = session.current_step
    if step is not None:
        step.status = "completed"
        step.completed_at = datetime.now(UTC)
    session.current_step_index = None
    session.current_step_id = None


def _on_complete(session: RepairSession) -> None:
    session.completion_status = "completed"
    session.ended_at = datetime.now(UTC)


def _terminate(session: RepairSession, status: str) -> None:
    session.completion_status = status
    session.ended_at = datetime.now(UTC)


_EFFECTS: dict[RepairEventType, Callable[[RepairSession], None]] = {
    E.START_STEP: _on_start_step,
    E.AWAIT_USER: _on_await_user,
    E.SUBMIT_RESULT: _on_submit_result,
    E.STEP_DONE: _on_step_done,
    E.COMPLETE: _on_complete,
}


def advance(session: RepairSession, event: RepairEventType) -> RepairSession:
    """Validate and apply one transition. The ONLY way ``status`` changes.

    Raises :class:`InvalidTransition` for any disallowed (state, event) pair or
    any failed guard (both map to HTTP 409 at the route).
    """
    state = session.status

    if state in TERMINAL_STATES:
        raise InvalidTransition(state, event, "session is in a terminal state")

    # --- generic, broadly-applicable events -----------------------------------
    if event is E.ABANDON:
        _terminate(session, "abandoned")
        session.status = S.ABANDONED
        _record(session, event)
        return session

    if event is E.PAUSE:
        if state is S.PAUSED:
            raise InvalidTransition(state, event, "already paused")
        session.paused_from = state.value
        session.status = S.PAUSED
        _record(session, event, paused_from=state.value)
        return session

    if event is E.RESUME:
        if state is not S.PAUSED:
            raise InvalidTransition(state, event, "not paused")
        prev = session.paused_from or S.READY.value
        session.status = RepairState(prev)
        _record(session, event, resumed_to=prev)
        return session

    if event is E.ESCALATE:
        if state not in _ESCALATABLE:
            raise InvalidTransition(state, event)
        _terminate(session, "escalated")
        session.status = S.ESCALATED
        _record(session, event)
        return session

    # --- guarded table transitions -------------------------------------------
    key = (state, event)
    if key not in _ALLOW:
        raise InvalidTransition(state, event)

    # Guard: starting a step requires a pending step.
    if event is E.START_STEP and session.next_pending_index() is None:
        raise InvalidTransition(state, event, "no pending steps left")

    # Guard: completing the session requires the plan to be exhausted.
    if event is E.COMPLETE and session.steps_remaining() > 0:
        raise InvalidTransition(state, event, "steps still remaining")

    # Guard: a step completes only with user confirmation + non-uncertain AI check.
    if event is E.VERIFY_CONFIRMED:
        ok, why = _can_complete_step(session)
        if not ok:
            raise InvalidTransition(state, event, why)

    next_state = _ALLOW[key]
    effect = _EFFECTS.get(event)
    if effect is not None:
        effect(session)
    session.status = next_state
    _record(session, event, to=next_state.value)
    return session
