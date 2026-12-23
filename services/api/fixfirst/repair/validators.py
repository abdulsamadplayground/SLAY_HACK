"""Strict validator for an :class:`AgentTurn` (spec §8).

Same spirit as ``explain/validators.py``: a turn produced by a live model is
*untrusted draft*. It is rejected (→ ``None``, caller falls back to the scripted
turn) when:
- it is not valid JSON / not the :class:`AgentTurn` shape;
- ``intent`` or ``verification_status`` is not a known enum value;
- ``proposed_action_id`` is set but not in THIS session's plan (a hallucinated
  or out-of-plan action is never executed — it forces clarification); or
- ``message`` contains a fabricated number (digits/percent) — numbers are
  injected by code, never authored by the model.
"""

from __future__ import annotations

import json
import logging
import re

from pydantic import ValidationError

from fixfirst.repair.models import AgentTurn

logger = logging.getLogger("fixfirst.repair.validators")

_NUMERIC_RE = re.compile(r"[0-9%]")

_VALID_INTENTS = {
    "instruction",
    "clarification",
    "verification",
    "pause",
    "escalation",
    "completion",
}
_VALID_VERIFICATION = {"confirmed", "uncertain", "failed", "not_applicable"}


def parse_and_validate_turn(
    raw_text: str | None,
    *,
    plan_action_ids: set[str],
) -> AgentTurn | None:
    if not raw_text:
        return None
    try:
        data = json.loads(raw_text)
    except (json.JSONDecodeError, TypeError) as exc:
        logger.info("agent turn not JSON: %s", exc)
        return None
    try:
        turn = AgentTurn.model_validate(data)
    except ValidationError as exc:
        logger.info("agent turn failed schema: %s", exc)
        return None
    return validate_turn(turn, plan_action_ids=plan_action_ids)


def validate_turn(turn: AgentTurn, *, plan_action_ids: set[str]) -> AgentTurn | None:
    """Validate an already-parsed turn. Returns it (cleaned) or ``None``."""
    if turn.intent not in _VALID_INTENTS:
        logger.info("agent turn has unknown intent %r; rejecting", turn.intent)
        return None
    if turn.verification_status not in _VALID_VERIFICATION:
        logger.info("agent turn has unknown verification_status; rejecting")
        return None
    # A proposed action id MUST be in this session's plan or the turn is rejected.
    if turn.proposed_action_id is not None and turn.proposed_action_id not in plan_action_ids:
        logger.info("agent proposed out-of-plan action_id %r; rejecting", turn.proposed_action_id)
        return None
    # Numbers are injected by code, never authored by the model.
    if turn.message and _NUMERIC_RE.search(turn.message):
        logger.info("agent message contains a number; rejecting")
        return None
    return turn
