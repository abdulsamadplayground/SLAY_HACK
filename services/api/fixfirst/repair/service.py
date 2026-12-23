"""``RepairSessionService`` — orchestrates store + plan + state machine + agent.

Routes stay thin: they translate HTTP to these calls and map exceptions to
status codes. Safety lives here and in the state machine, never in the model:

- Eligibility is re-derived server-side from the case's verdict snapshot; a
  ``DO_NOT_DIY`` case can never create a session (``EligibilityError`` → 403).
- The verdict is consumed as a snapshot; it is never recomputed or relaxed.
- A turn's agent output is validated and may update a step's verification
  result, but only the state machine advances state (and never on uncertainty).
- The expert hand-off (nearby shops + "let an expert take over") is attached on
  escalation and on an unresolved completion, via the existing OSM lookup.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable

from fixfirst.demo_mode import DEMO_CASES
from fixfirst.nearby import find_nearby_shops
from fixfirst.pipeline import run_diagnosis
from fixfirst.repair.agent import (
    AgentContext,
    LiveAgentProvider,
    LLMAgentProvider,
    ScriptedAgentProvider,
)
from fixfirst.repair.models import (
    AgentTurn,
    RepairEventType,
    RepairSession,
    RepairState,
)
from fixfirst.repair.plan import RepairPlanBuilder
from fixfirst.repair.state_machine import advance as sm_advance
from fixfirst.repair.store import InMemorySessionStore
from fixfirst.schema import DiagnosisReport, NearbyResult

NearbyFn = Callable[[str, str], NearbyResult]


class EligibilityError(Exception):
    """A case that may not start a session (DO_NOT_DIY). Maps to HTTP 403."""


class CaseNotFoundError(Exception):
    """An unknown case id with no inline report. Maps to HTTP 404."""


def _choose_provider() -> LiveAgentProvider:
    """Scripted by default (spec §8). The live provider is used only when the
    existing key is present AND it is explicitly switched on — scripted stays
    the demo and test path regardless."""
    import os

    live = LLMAgentProvider()
    want_live = os.environ.get("FIXFIRST_LIVE_AGENT", "").lower() in ("1", "true", "yes", "on")
    if want_live and live.enabled:
        return live
    return ScriptedAgentProvider()


class RepairSessionService:
    def __init__(
        self,
        store: InMemorySessionStore | None = None,
        plan_builder: RepairPlanBuilder | None = None,
        agent: LiveAgentProvider | None = None,
        nearby_fn: NearbyFn | None = None,
    ) -> None:
        self.store = store or InMemorySessionStore()
        self.plan_builder = plan_builder or RepairPlanBuilder()
        self.agent = agent or _choose_provider()
        self.nearby_fn = nearby_fn or find_nearby_shops

    # --- case resolution ------------------------------------------------------
    def _resolve_case(
        self, case_id: str, report: dict | None
    ) -> tuple[str, str, list[str]]:
        """Return ``(category, verdict, approved_action_ids)`` for a case.

        Prefers an inline report (the live UI path); otherwise resolves a demo
        case id by re-running the deterministic diagnosis server-side (fully
        server-authoritative — used by tests and the curl self-test)."""
        if report is not None:
            rep = DiagnosisReport.model_validate(report)
            return rep.category, rep.verdict, [s.action_id for s in rep.safe_steps]

        demo = DEMO_CASES.get(case_id)
        if demo is None:
            raise CaseNotFoundError(case_id)
        rep = run_diagnosis(demo["intake"], request_id=f"demo-{case_id}", mode_hint="demo")
        return rep.category, rep.verdict, [s.action_id for s in rep.safe_steps]

    # --- lifecycle ------------------------------------------------------------
    def create_session(
        self,
        *,
        case_id: str,
        postcode: str = "",
        report: dict | None = None,
        user_session_id: str = "",
    ) -> RepairSession:
        category, verdict, approved = self._resolve_case(case_id, report)

        # Eligibility re-checked server-side (spec §5): hard stops never start.
        if verdict == "DO_NOT_DIY":
            raise EligibilityError(
                "This diagnosis is a hard stop (DO_NOT_DIY). Guided repair is not "
                "available — please use the professional help options instead."
            )

        session_id = uuid.uuid4().hex
        plan = self.plan_builder.build(
            session_id=session_id,
            category=category,
            verdict=verdict,
            approved_action_ids=approved,
        )
        session = RepairSession(
            id=session_id,
            case_id=case_id,
            user_session_id=user_session_id,
            safety_verdict=verdict,  # snapshot
            category=category,
            postcode=postcode,
            repair_plan=plan,
            provider=self.agent.name,
            model=getattr(getattr(self.agent, "llm", None), "config", None).model
            if self.agent.name == "live"
            else "",
            session_mode="live" if self.agent.name == "live" else "scripted",
        )
        return self.store.save(session)

    def get(self, session_id: str) -> RepairSession | None:
        return self.store.get(session_id)

    def advance(self, session_id: str, event: RepairEventType) -> RepairSession:
        session = self._require(session_id)
        sm_advance(session, event)  # raises InvalidTransition -> 409 at route
        # Attach the expert hand-off when the flow ends outside a clean finish.
        if session.status is RepairState.ESCALATED:
            self._attach_nearby(session)
        elif (
            session.status is RepairState.COMPLETED
            and session.outcome_reported_by_user is False
        ):
            # Offer shops too if the user already told us it is still not working.
            self._attach_nearby(session)
        return self.store.save(session)

    def turn(
        self,
        session_id: str,
        *,
        user_message: str = "",
        frame_bytes: bytes | None = None,
        frame_mime: str = "image/jpeg",
    ) -> AgentTurn:
        session = self._require(session_id)
        intent_hint = _intent_for_state(session.status)
        ctx = AgentContext(
            session=session,
            step=session.current_step,
            user_message=user_message,
            frame_bytes=frame_bytes,
            frame_mime=frame_mime,
            intent_hint=intent_hint,
        )
        turn = self.agent.respond(ctx)

        # Record the agent's read of the frame on the current step — but only the
        # state machine ever advances, and never on uncertainty.
        if (
            intent_hint == "verification"
            and session.current_step is not None
            and turn.verification_status in ("confirmed", "uncertain", "failed", "not_applicable")
        ):
            session.current_step.verification_result = turn.verification_status
            self.store.save(session)
        return turn

    def complete(self, session_id: str, *, outcome_reported_by_user: bool) -> dict:
        session = self._require(session_id)
        session.outcome_reported_by_user = outcome_reported_by_user
        # If the user says it still does not work, surface the expert hand-off.
        if not outcome_reported_by_user and session.nearby_shops is None:
            self._attach_nearby(session)
        self.store.save(session)
        return self.summary(session_id)

    def summary(self, session_id: str) -> dict:
        session = self._require(session_id)
        attempted = [s for s in session.repair_plan if s.status != "pending"]
        completed = [s for s in session.repair_plan if s.status == "completed"]
        unresolved = [s for s in session.repair_plan if s.status != "completed"]
        return {
            "session_id": session.id,
            "case_id": session.case_id,
            "status": session.status.value,
            "completion_status": session.completion_status,
            "safety_verdict": session.safety_verdict,
            "session_mode": session.session_mode,
            "provider": session.provider,
            "steps_total": len(session.repair_plan),
            "steps_attempted": len(attempted),
            "steps_completed": len(completed),
            "steps_unresolved": len(unresolved),
            # The user's own verdict on whether the device works — recorded
            # separately from how many steps the app marked complete.
            "outcome_reported_by_user": session.outcome_reported_by_user,
            "ai_verified_steps": sum(
                1 for s in session.repair_plan if s.verification_result == "confirmed"
            ),
            "steps": [
                {
                    "action_id": s.action_id,
                    "status": s.status,
                    "user_confirmation": s.user_confirmation,
                    "verification_result": s.verification_result,
                }
                for s in session.repair_plan
            ],
            "nearby_shops": session.nearby_shops.model_dump() if session.nearby_shops else None,
            "expert_handoff": session.status.value in ("ESCALATED",)
            or (session.outcome_reported_by_user is False),
        }

    # --- helpers --------------------------------------------------------------
    def _require(self, session_id: str) -> RepairSession:
        session = self.store.get(session_id)
        if session is None:
            raise CaseNotFoundError(session_id)
        return session

    def _attach_nearby(self, session: RepairSession) -> None:
        if session.nearby_shops is not None:
            return
        try:
            session.nearby_shops = self.nearby_fn(session.postcode, session.category)
        except Exception:  # noqa: BLE001 - hand-off is best-effort, never fatal
            session.nearby_shops = None


def _intent_for_state(state: RepairState) -> str:
    if state is RepairState.VISUAL_VERIFICATION:
        return "verification"
    if state is RepairState.CLARIFICATION_REQUIRED:
        return "clarification"
    return "instruction"


# --- process-wide singleton for the routes -----------------------------------
_SERVICE: RepairSessionService | None = None


def get_service() -> RepairSessionService:
    global _SERVICE
    if _SERVICE is None:
        _SERVICE = RepairSessionService()
    return _SERVICE


def _reset_service() -> None:
    """Test helper: drop the singleton so a fresh store/provider is built."""
    global _SERVICE
    _SERVICE = None
