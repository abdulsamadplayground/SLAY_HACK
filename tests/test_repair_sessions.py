"""S13 Live Guided Repair tests (scripted mode; all network mocked).

Covers the plan builder, the state-machine allow/deny table and safety guards,
the scripted agent + validator, the LLM provider's fallback, the service's
eligibility + escalation hand-off, and the HTTP routes end-to-end.
"""

from __future__ import annotations

import struct

import pytest
from fastapi.testclient import TestClient
from fixfirst.main import app
from fixfirst.repair import service as service_mod
from fixfirst.repair.agent import (
    AgentContext,
    LLMAgentProvider,
    ScriptedAgentProvider,
)
from fixfirst.repair.models import AgentTurn
from fixfirst.repair.models import RepairEventType as E
from fixfirst.repair.models import RepairState as S
from fixfirst.repair.plan import RepairPlanBuilder
from fixfirst.repair.service import (
    CaseNotFoundError,
    EligibilityError,
    RepairSessionService,
)
from fixfirst.repair.state_machine import InvalidTransition, advance
from fixfirst.repair.validators import parse_and_validate_turn, validate_turn
from fixfirst.schema import NearbyResult


def _tiny_jpeg() -> bytes:
    exif = b"Exif\x00\x00GPS_SECRET"
    app1 = b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif
    return b"\xff\xd8" + app1 + b"\xff\xd9"


def _fake_nearby(postcode: str, category: str) -> NearbyResult:
    return NearbyResult(
        postcode=postcode or "TEST",
        category=category,
        shops=[],
        status="no_results",
        note="(mocked)",
    )


@pytest.fixture
def svc() -> RepairSessionService:
    return RepairSessionService(nearby_fn=_fake_nearby, agent=ScriptedAgentProvider())


def _drive_to_ready(svc: RepairSessionService, case_id: str = "vac-lost-suction"):
    s = svc.create_session(case_id=case_id, postcode="SW1A 1AA")
    svc.advance(s.id, E.ACKNOWLEDGE_SAFETY)
    svc.advance(s.id, E.CONFIRM_SAFETY)
    svc.advance(s.id, E.CONFIRM_DEVICE)
    return s


def _complete_one_step(svc: RepairSessionService, sid: str) -> None:
    svc.advance(sid, E.START_STEP)
    svc.advance(sid, E.AWAIT_USER)
    svc.advance(sid, E.SUBMIT_RESULT)
    svc.turn(sid)  # scripted verification -> not_applicable
    svc.advance(sid, E.VERIFY_CONFIRMED)
    svc.advance(sid, E.STEP_DONE)


# --- plan builder ------------------------------------------------------------
def test_plan_builder_safe_resolves_approved_ids_in_order() -> None:
    plan = RepairPlanBuilder().build(
        session_id="sid",
        category="vacuum_cleaner",
        verdict="SAFE_TO_TRY",
        approved_action_ids=["vac_empty_clear", "common_check_power"],
    )
    assert [p.action_id for p in plan] == ["vac_empty_clear", "common_check_power"]
    assert plan[0].stop_conditions  # preconditions/stop attached from the library


def test_plan_builder_check_first_restricts_to_preliminary_checks() -> None:
    plan = RepairPlanBuilder().build(
        session_id="sid",
        category="vacuum_cleaner",
        verdict="CHECK_FIRST",
        approved_action_ids=["vac_empty_clear", "common_check_power", "common_read_manual"],
    )
    ids = [p.action_id for p in plan]
    assert "vac_empty_clear" not in ids  # broader intervention dropped
    assert ids == ["common_check_power", "common_read_manual"]


def test_plan_builder_do_not_diy_is_empty() -> None:
    plan = RepairPlanBuilder().build(
        session_id="sid",
        category="vacuum_cleaner",
        verdict="DO_NOT_DIY",
        approved_action_ids=["vac_empty_clear"],
    )
    assert plan == []


def test_plan_builder_drops_unknown_action_id() -> None:
    plan = RepairPlanBuilder().build(
        session_id="sid",
        category="vacuum_cleaner",
        verdict="SAFE_TO_TRY",
        approved_action_ids=["not_a_real_action", "vac_empty_clear"],
    )
    assert [p.action_id for p in plan] == ["vac_empty_clear"]  # invented id never kept


# --- state machine -----------------------------------------------------------
def test_state_machine_happy_path(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    assert svc.get(s.id).status is S.READY
    while svc.get(s.id).steps_remaining() > 0:
        _complete_one_step(svc, s.id)
    svc.advance(s.id, E.COMPLETE)
    assert svc.get(s.id).status is S.COMPLETED
    assert svc.get(s.id).completion_status == "completed"


def test_state_machine_invalid_transition_raises(svc: RepairSessionService) -> None:
    s = svc.create_session(case_id="vac-lost-suction")
    with pytest.raises(InvalidTransition):
        advance(svc.get(s.id), E.START_STEP)  # cannot start a step from CREATED


def test_verify_confirmed_blocked_when_uncertain(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    svc.advance(s.id, E.START_STEP)
    svc.advance(s.id, E.AWAIT_USER)
    svc.advance(s.id, E.SUBMIT_RESULT)  # sets user_confirmation
    svc.get(s.id).current_step.verification_result = "uncertain"
    with pytest.raises(InvalidTransition):
        advance(svc.get(s.id), E.VERIFY_CONFIRMED)


def test_verify_confirmed_blocked_without_user_confirmation(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    sess = svc.get(s.id)
    # Manually walk to VISUAL_VERIFICATION without SUBMIT_RESULT setting confirmation.
    advance(sess, E.START_STEP)
    advance(sess, E.AWAIT_USER)
    advance(sess, E.SUBMIT_RESULT)
    sess.current_step.user_confirmation = False  # force the unsafe condition
    with pytest.raises(InvalidTransition):
        advance(sess, E.VERIFY_CONFIRMED)


def test_complete_blocked_while_steps_remain(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    with pytest.raises(InvalidTransition):
        advance(svc.get(s.id), E.COMPLETE)


def test_pause_resume_returns_to_prior_state(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    svc.advance(s.id, E.START_STEP)
    assert svc.get(s.id).status is S.INSTRUCTION_ACTIVE
    svc.advance(s.id, E.PAUSE)
    assert svc.get(s.id).status is S.PAUSED
    svc.advance(s.id, E.RESUME)
    assert svc.get(s.id).status is S.INSTRUCTION_ACTIVE


def test_abandon_terminates(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    svc.advance(s.id, E.ABANDON)
    assert svc.get(s.id).status is S.ABANDONED
    with pytest.raises(InvalidTransition):
        advance(svc.get(s.id), E.START_STEP)  # terminal: nothing further allowed


def test_escalate_from_active_state(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    svc.advance(s.id, E.ESCALATE)
    assert svc.get(s.id).status is S.ESCALATED
    assert svc.get(s.id).completion_status == "escalated"


def test_clarification_loop(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    sess = svc.get(s.id)
    advance(sess, E.START_STEP)
    advance(sess, E.AWAIT_USER)
    advance(sess, E.SUBMIT_RESULT)
    advance(sess, E.REQUEST_CLARIFICATION)
    assert sess.status is S.CLARIFICATION_REQUIRED
    advance(sess, E.RETRY_VERIFICATION)
    assert sess.status is S.VISUAL_VERIFICATION


# --- service: eligibility + snapshot ----------------------------------------
def test_do_not_diy_cannot_start(svc: RepairSessionService) -> None:
    with pytest.raises(EligibilityError):
        svc.create_session(case_id="vac-burning")


def test_create_from_demo_snapshots_verdict_and_builds_plan(svc: RepairSessionService) -> None:
    s = svc.create_session(case_id="vac-lost-suction")
    assert s.safety_verdict == "SAFE_TO_TRY"  # snapshot, not recomputed
    assert len(s.repair_plan) > 0
    assert s.session_mode == "scripted"


def test_create_from_inline_report(svc: RepairSessionService) -> None:
    report = {
        "request_id": "r1",
        "category": "power_tool",
        "mode": "template",
        "verdict": "SAFE_TO_TRY",
        "headline": "h",
        "summary": "s",
        "outcome": {"abstained": True},
        "safe_steps": [
            {"action_id": "tool_clean_vents", "text": "clean vents"},
            {"action_id": "common_check_power", "text": "check power"},
        ],
    }
    s = svc.create_session(case_id="inline", report=report)
    assert s.category == "power_tool"
    assert [p.action_id for p in s.repair_plan] == ["tool_clean_vents", "common_check_power"]


def test_unknown_case_raises(svc: RepairSessionService) -> None:
    with pytest.raises(CaseNotFoundError):
        svc.create_session(case_id="does-not-exist")


# --- scripted agent + validator ---------------------------------------------
def test_scripted_instruction_turn_uses_in_plan_action(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    svc.advance(s.id, E.START_STEP)
    turn = svc.turn(s.id, user_message="what now?")
    assert turn.intent == "instruction"
    assert turn.proposed_action_id in {p.action_id for p in svc.get(s.id).repair_plan}
    assert turn.source == "scripted"


def test_scripted_verification_never_claims_confirmed() -> None:
    agent = ScriptedAgentProvider()
    from fixfirst.repair.models import RepairSession

    sess = RepairSession(id="x", case_id="c", safety_verdict="SAFE_TO_TRY")
    ctx = AgentContext(session=sess, step=None, intent_hint="verification")
    turn = agent.respond(ctx)
    assert turn.verification_status == "not_applicable"


def test_validator_rejects_out_of_plan_action() -> None:
    turn = AgentTurn(intent="instruction", message="do it", proposed_action_id="ghost")
    assert validate_turn(turn, plan_action_ids={"vac_empty_clear"}) is None


def test_validator_rejects_number_in_message() -> None:
    turn = AgentTurn(intent="instruction", message="there are 3 screws")
    assert validate_turn(turn, plan_action_ids=set()) is None


def test_validator_rejects_unknown_intent() -> None:
    turn = AgentTurn(intent="freestyle", message="hi")
    assert validate_turn(turn, plan_action_ids=set()) is None


def test_validator_accepts_clean_turn() -> None:
    turn = AgentTurn(
        intent="instruction", message="open the lid", proposed_action_id="vac_empty_clear"
    )
    assert validate_turn(turn, plan_action_ids={"vac_empty_clear"}) is not None


def test_parse_and_validate_rejects_non_json() -> None:
    assert parse_and_validate_turn("not json", plan_action_ids=set()) is None


# --- LLM provider fallback ---------------------------------------------------
def _make_ctx() -> AgentContext:
    from fixfirst.repair.models import RepairSession, RepairStep

    step = RepairStep(
        id="st", repair_session_id="s", action_id="vac_empty_clear", instruction="empty it"
    )
    sess = RepairSession(id="s", case_id="c", safety_verdict="SAFE_TO_TRY", repair_plan=[step])
    sess.current_step_index = 0
    return AgentContext(session=sess, step=step, intent_hint="instruction")


class _EnabledLLM:
    enabled = True

    class config:
        base_url = "https://example.test/v1"
        model = "gpt-4o-mini"
        timeout_s = 1.0
        max_tokens = 100
        temperature = 0.2
        api_key = "sk-test"


def test_llm_provider_falls_back_to_scripted_on_error(monkeypatch) -> None:
    prov = LLMAgentProvider(llm=_EnabledLLM())

    def _boom(*a, **k):
        raise RuntimeError("network down")

    monkeypatch.setattr("fixfirst.repair.agent.httpx.post", _boom)
    turn = prov.respond(_make_ctx())
    assert turn.source == "scripted"  # graceful fallback
    assert turn.intent == "instruction"


def test_llm_provider_falls_back_on_invalid_turn(monkeypatch) -> None:
    prov = LLMAgentProvider(llm=_EnabledLLM())

    class _Resp:
        def raise_for_status(self):
            pass

        def json(self):
            # proposes an action not in the plan -> validator rejects -> fallback
            return {
                "choices": [
                    {"message": {"content": '{"intent":"instruction","message":"x",'
                     '"proposed_action_id":"ghost_action","verification_status":"not_applicable"}'}}
                ]
            }

    monkeypatch.setattr("fixfirst.repair.agent.httpx.post", lambda *a, **k: _Resp())
    turn = prov.respond(_make_ctx())
    assert turn.source == "scripted"


def test_llm_provider_passes_valid_turn(monkeypatch) -> None:
    prov = LLMAgentProvider(llm=_EnabledLLM())

    class _Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {"message": {"content": '{"intent":"instruction","message":"open the lid",'
                     '"proposed_action_id":"vac_empty_clear","verification_status":"not_applicable"}'}}
                ]
            }

    monkeypatch.setattr("fixfirst.repair.agent.httpx.post", lambda *a, **k: _Resp())
    turn = prov.respond(_make_ctx())
    assert turn.source == "live"
    assert turn.proposed_action_id == "vac_empty_clear"


# --- escalation hand-off + summary ------------------------------------------
def test_escalation_attaches_nearby_shops(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    svc.advance(s.id, E.ESCALATE)
    sess = svc.get(s.id)
    assert sess.nearby_shops is not None
    assert sess.nearby_shops.note == "(mocked)"
    summary = svc.summary(s.id)
    assert summary["expert_handoff"] is True


def test_summary_records_user_confirmation_separately(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    _complete_one_step(svc, s.id)
    summary = svc.summary(s.id)
    # one step completed via explicit user confirmation; scripted AI never
    # "confirmed" it, so ai_verified_steps stays 0 (recorded separately).
    assert summary["steps_completed"] == 1
    assert summary["ai_verified_steps"] == 0
    assert summary["steps"][0]["user_confirmation"] is True
    assert summary["steps"][0]["verification_result"] == "not_applicable"


def test_unresolved_completion_offers_handoff(svc: RepairSessionService) -> None:
    s = _drive_to_ready(svc)
    while svc.get(s.id).steps_remaining() > 0:
        _complete_one_step(svc, s.id)
    svc.advance(s.id, E.COMPLETE)
    summary = svc.complete(s.id, outcome_reported_by_user=False)
    assert summary["outcome_reported_by_user"] is False
    assert summary["nearby_shops"] is not None  # hand-off surfaced


# --- HTTP routes (TestClient) ------------------------------------------------
@pytest.fixture
def client(monkeypatch) -> TestClient:
    # Fresh singleton with mocked nearby lookup so routes never hit the network.
    service_mod._reset_service()
    svc = RepairSessionService(nearby_fn=_fake_nearby, agent=ScriptedAgentProvider())
    monkeypatch.setattr(service_mod, "_SERVICE", svc)
    return TestClient(app)


def test_route_do_not_diy_refused_403(client: TestClient) -> None:
    resp = client.post("/api/sessions", json={"case_id": "vac-burning"})
    assert resp.status_code == 403


def test_route_full_scripted_journey_with_frame(client: TestClient) -> None:
    created = client.post("/api/sessions", json={"case_id": "vac-lost-suction", "postcode": "SW1A 1AA"})
    assert created.status_code == 200
    sid = created.json()["id"]

    for ev in ("ACKNOWLEDGE_SAFETY", "CONFIRM_SAFETY", "CONFIRM_DEVICE"):
        assert client.post(f"/api/sessions/{sid}/advance", json={"event": ev}).status_code == 200

    # First step, posting a sample image as the camera frame on verification.
    assert client.post(f"/api/sessions/{sid}/advance", json={"event": "START_STEP"}).status_code == 200
    client.post(f"/api/sessions/{sid}/advance", json={"event": "AWAIT_USER"})
    client.post(f"/api/sessions/{sid}/advance", json={"event": "SUBMIT_RESULT"})
    turn = client.post(
        f"/api/sessions/{sid}/turn",
        data={"user_message": "here it is"},
        files={"frame": ("frame.jpg", _tiny_jpeg(), "image/jpeg")},
    )
    assert turn.status_code == 200
    assert turn.json()["intent"] == "verification"
    assert client.post(f"/api/sessions/{sid}/advance", json={"event": "VERIFY_CONFIRMED"}).status_code == 200
    client.post(f"/api/sessions/{sid}/advance", json={"event": "STEP_DONE"})

    # Escalate to the expert hand-off and confirm shops are attached.
    esc = client.post(f"/api/sessions/{sid}/advance", json={"event": "ESCALATE"})
    assert esc.status_code == 200
    assert esc.json()["nearby_shops"] is not None

    summary = client.get(f"/api/sessions/{sid}/summary")
    assert summary.status_code == 200
    assert summary.json()["steps_completed"] == 1


def test_route_invalid_transition_409(client: TestClient) -> None:
    created = client.post("/api/sessions", json={"case_id": "vac-lost-suction"})
    sid = created.json()["id"]
    # START_STEP from CREATED is not allowed.
    resp = client.post(f"/api/sessions/{sid}/advance", json={"event": "START_STEP"})
    assert resp.status_code == 409


def test_route_unknown_event_422(client: TestClient) -> None:
    created = client.post("/api/sessions", json={"case_id": "vac-lost-suction"})
    sid = created.json()["id"]
    resp = client.post(f"/api/sessions/{sid}/advance", json={"event": "NONSENSE"})
    assert resp.status_code == 422


def test_route_unknown_session_404(client: TestClient) -> None:
    assert client.get("/api/sessions/nope").status_code == 404
