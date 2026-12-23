"""``RepairPlanBuilder`` — turn an approved diagnosis into an ordered plan.

The plan is *data*, assembled by resolving the report's already-approved
``action_id``s against the curated safe-action library (the same library the
diagnosis used). The builder never mints a new action or authors a procedure:
an id that is not in the library for this category is dropped, so a step can
only ever reference a curated, unplugged-safe action.

Verdict shapes the plan (spec §5):
- ``SAFE_TO_TRY`` → every approved action becomes a step, in order.
- ``CHECK_FIRST`` → restricted to the preliminary *check* actions only; the
  session will not proceed to broader intervention guidance.
- ``DO_NOT_DIY`` → no plan (the session is refused upstream).
"""

from __future__ import annotations

import uuid

from fixfirst.repair.models import RepairStep
from fixfirst.safety.registry import SafetyKnowledge, load_safety_knowledge

# The curated actions that count as preliminary, unplugged-safe *checks*. For a
# CHECK_FIRST verdict the plan is restricted to these (spec §5): inspection and
# power/manual checks, never component handling or intervention.
PRELIMINARY_CHECK_ACTION_IDS = frozenset(
    {
        "common_unplug_cool",
        "common_check_power",
        "common_inspect_lead",
        "common_read_manual",
    }
)


class RepairPlanBuilder:
    """Builds ``list[RepairStep]`` from a case's approved action ids."""

    def __init__(self, knowledge: SafetyKnowledge | None = None) -> None:
        self.knowledge = knowledge or load_safety_knowledge()

    def build(
        self,
        *,
        session_id: str,
        category: str,
        verdict: str,
        approved_action_ids: list[str],
    ) -> list[RepairStep]:
        if verdict == "DO_NOT_DIY":
            return []  # hard stops carry no plan, ever

        restrict = verdict == "CHECK_FIRST"
        steps: list[RepairStep] = []
        seen: set[str] = set()
        for aid in approved_action_ids:
            if aid in seen:
                continue
            if restrict and aid not in PRELIMINARY_CHECK_ACTION_IDS:
                continue
            action = self.knowledge.action_by_id(aid)
            if action is None:
                continue  # not in the library for this category -> never invented
            seen.add(aid)
            steps.append(
                RepairStep(
                    id=uuid.uuid4().hex,
                    repair_session_id=session_id,
                    action_id=action.id,
                    instruction=action.text,
                    preconditions=list(action.preconditions),
                    expected_observation=_expected_observation(action.text),
                    stop_conditions=list(action.stop_if),
                )
            )
        return steps


def _expected_observation(instruction: str) -> str:
    """A short, honest, template expected-observation prompt for a step. Kept
    generic (no fabricated specifics) — the agent paraphrases, never invents."""
    return "After doing this, look at the device and note what changed, if anything."
