"""S5 diagnosis service tests, including Gate 2 (>=5 cases end-to-end).

Template mode (no LLM, no model/index, no media) must always yield a valid
report; the LLM path is exercised with a fake provider so no network is used.
"""

from __future__ import annotations

import json

import pytest
from fixfirst import ml_adapter
from fixfirst.demo_mode import DEMO_CASES
from fixfirst.explain.provider import LLMConfig, LLMProvider
from fixfirst.media_adapter import MediaFindings
from fixfirst.ml_adapter import OutcomePrediction, RetrievalResult, RetrievedCase
from fixfirst.pipeline import run_diagnosis
from fixfirst.schema import DiagnosisReport, IntakeRequest


def _assert_report_invariants(report: DiagnosisReport) -> None:
    assert isinstance(report, DiagnosisReport)
    assert report.verdict in {"SAFE_TO_TRY", "CHECK_FIRST", "DO_NOT_DIY"}
    if report.verdict == "DO_NOT_DIY":
        assert report.safe_steps == [], "hard stop must carry no safe steps"
        assert report.escalation, "hard stop must carry escalation text"
    # outcome is always present (may be abstained); probabilities sum ~1 if shown
    assert report.outcome is not None
    if report.outcome.probabilities is not None:
        assert abs(sum(report.outcome.probabilities.values()) - 1.0) < 1e-6


# --- Gate 2 ------------------------------------------------------------------
def test_gate2_all_demo_cases_end_to_end(capsys) -> None:
    valid = 0
    for case_id, case in DEMO_CASES.items():
        report = run_diagnosis(case["intake"], request_id=f"demo-{case_id}", mode_hint="demo")
        _assert_report_invariants(report)
        assert report.verdict == case["expect"], f"{case_id}: {report.verdict} != {case['expect']}"
        # report must be JSON-serialisable
        json.dumps(report.model_dump())
        valid += 1
    with capsys.disabled():
        print(f"\n[gate2] valid end-to-end reports = {valid}/{len(DEMO_CASES)} (template mode)")
    assert valid >= 5, "Gate 2 requires >= 5 end-to-end reports"


def test_template_mode_runs_with_no_llm_and_no_media() -> None:
    report = run_diagnosis(IntakeRequest(category="vacuum_cleaner", text="it lost suction"))
    assert report.mode == "template"
    assert report.verdict == "SAFE_TO_TRY"
    _assert_report_invariants(report)


def test_hard_stop_report_has_no_action_ids() -> None:
    report = run_diagnosis(
        IntakeRequest(category="small_kitchen_appliance", text="water got inside the base")
    )
    assert report.verdict == "DO_NOT_DIY"
    assert report.safe_steps == []
    blob = json.dumps(report.model_dump())
    assert "action_id" not in blob  # no step objects at all
    assert report.safety_rule_ids, "fired rule ids should be recorded"


# --- numbers come from code, not the LLM -------------------------------------
class _FakeProvider(LLMProvider):
    def __init__(self, payload: str) -> None:
        super().__init__()
        self._payload = payload

    @property
    def enabled(self) -> bool:  # type: ignore[override]
        return True

    def generate(self, messages):  # type: ignore[override]
        return self._payload


@pytest.fixture
def stub_ml(monkeypatch):
    cases = [
        RetrievedCase("c1", "motor lost power, replaced belt", "vacuum_cleaner", "GBR", 2022, "fixed", "spare part", 0.91),
        RetrievedCase("c2", "no suction, cleaned filter", "vacuum_cleaner", "USA", 2021, "fixed", "cleaning", 0.88),
        RetrievedCase("c3", "motor dead, scrapped", "vacuum_cleaner", "GBR", 2020, "end_of_life", "spare part", 0.80),
    ]
    retrieval = RetrievalResult(
        cases=cases,
        sample_size=30,
        outcome_counts={"fixed": 20, "repairable": 6, "end_of_life": 4},
        index_version="idx-test",
        data_stamp="2026-12-20",
    )
    prediction = OutcomePrediction(
        abstained=False, calibrated=True,
        probabilities={"fixed": 0.7, "repairable": 0.2, "end_of_life": 0.1},
        sample_size=30, model_version="m-test", data_stamp="2026-12-20",
    )
    monkeypatch.setattr(ml_adapter, "retrieve", lambda *a, **k: retrieval)
    monkeypatch.setattr(ml_adapter, "predict_outcome", lambda *a, **k: prediction)
    return retrieval, prediction


def test_llm_path_uses_code_numbers_not_llm(stub_ml) -> None:
    # Number-free LLM prose + a valid case cite (plus one bogus) + a step.
    payload = json.dumps({
        "headline": "Likely a cleanable blockage",
        "summary": "Similar cases point to a blocked filter you can often clear yourself.",
        "causes": [{"text": "Clogged filter", "supporting_case_ids": ["c2", "not-real"]}],
        "recommended_action_ids": ["vac_clean_filters"],
    })
    report = run_diagnosis(
        IntakeRequest(category="vacuum_cleaner", text="no suction"),
        provider=_FakeProvider(payload),
    )
    assert report.mode == "llm"
    # numbers are the model's, injected by code — NOT from the LLM prose
    assert report.outcome.probabilities == {"fixed": 0.7, "repairable": 0.2, "end_of_life": 0.1}
    assert report.outcome.calibrated is True
    assert report.outcome.sample_size == 30
    # unknown case id was dropped; valid one kept
    assert report.candidate_causes[0].supporting_case_ids == ["c2"]
    # recommended action id resolved to curated step text
    assert any(s.action_id == "vac_clean_filters" for s in report.safe_steps)
    assert report.provenance.model_version == "m-test"


def test_llm_numbers_in_prose_fall_back_to_template(stub_ml) -> None:
    # The validator rejects any LLM prose carrying a digit/percent, so a draft
    # that smuggles numbers never reaches the report: the pipeline uses template
    # mode and no bogus figure can leak in.
    payload = json.dumps({
        "headline": "Likely a cleanable blockage",
        "summary": "Similar cases suggest a 999% chance of success and 5000 repairs.",
        "causes": [{"text": "Clogged filter", "supporting_case_ids": ["c2"]}],
        "recommended_action_ids": ["vac_clean_filters"],
    })
    report = run_diagnosis(
        IntakeRequest(category="vacuum_cleaner", text="no suction"),
        provider=_FakeProvider(payload),
    )
    assert report.mode == "template"
    blob = json.dumps(report.model_dump())
    assert "999" not in blob and "5000" not in blob


def test_llm_invalid_json_falls_back_to_template(stub_ml) -> None:
    report = run_diagnosis(
        IntakeRequest(category="vacuum_cleaner", text="no suction"),
        provider=_FakeProvider("not json at all"),
    )
    assert report.mode == "template"
    _assert_report_invariants(report)


def test_post_gate_strips_steps_if_llm_prose_adds_hazard(stub_ml) -> None:
    # pre-gate is SAFE_TO_TRY, but the LLM prose introduces a burning smell;
    # the post-gate must escalate to DO_NOT_DIY and drop all steps.
    payload = json.dumps({
        "headline": "Try a quick clean",
        "summary": "Note: users reported a burning smell when running it.",
        "causes": [],
        "recommended_action_ids": ["vac_clean_filters"],
    })
    report = run_diagnosis(
        IntakeRequest(category="vacuum_cleaner", text="no suction"),
        provider=_FakeProvider(payload),
    )
    assert report.verdict == "DO_NOT_DIY"
    assert report.safe_steps == []
    assert report.escalation


def test_llm_not_called_for_hard_stop(stub_ml) -> None:
    # Even with an enabled provider, a pre-gate hard stop must not use the LLM.
    class _Boom(LLMProvider):
        @property
        def enabled(self):  # type: ignore[override]
            return True

        def generate(self, messages):  # type: ignore[override]
            raise AssertionError("LLM must not be called on a DO_NOT_DIY case")

    report = run_diagnosis(
        IntakeRequest(category="power_tool", text="the battery is swollen and hot"),
        provider=_Boom(),
    )
    assert report.verdict == "DO_NOT_DIY"
    assert report.safe_steps == []


def test_outcome_estimate_from_similar_cases_when_model_abstains(monkeypatch) -> None:
    retrieval = RetrievalResult(
        cases=[RetrievedCase(f"c{i}", "x", outcome="fixed") for i in range(10)],
        sample_size=10,
        outcome_counts={"fixed": 7, "repairable": 2, "end_of_life": 1},
    )
    monkeypatch.setattr(ml_adapter, "retrieve", lambda *a, **k: retrieval)
    monkeypatch.setattr(ml_adapter, "predict_outcome", lambda *a, **k: OutcomePrediction(abstained=True))
    report = run_diagnosis(IntakeRequest(category="vacuum_cleaner", text="it lost suction"))
    assert report.outcome.basis == "similar_cases"
    assert report.outcome.calibrated is False
    assert report.outcome.probabilities["fixed"] == pytest.approx(0.7)
    assert report.outcome.sample_size == 10


# --- uploaded media reaches the safety gate + report -------------------------
def test_uploaded_photo_flag_forces_hard_stop_in_pipeline() -> None:
    # A photo flag supplied on the intake (as the upload route does) must drive
    # the deterministic gate to DO_NOT_DIY, with no steps and escalation text.
    report = run_diagnosis(
        IntakeRequest(
            category="power_tool", text="works otherwise", photo_flags=["exposed_wiring"]
        )
    )
    assert report.verdict == "DO_NOT_DIY"
    assert report.safe_steps == []
    assert report.escalation


def test_media_findings_populate_evidence_block() -> None:
    media = MediaFindings(
        photo_flags=["grinding"],
        audio_flags=["grinding"],
        ocr_text="model XZ-200",
        audio_descriptor="rhythmic grinding noise",
        photo_notes=["grinding"],
    )
    report = run_diagnosis(
        IntakeRequest(category="vacuum_cleaner", text="odd noise", audio_flags=["grinding"]),
        media=media,
    )
    assert report.evidence is not None
    assert report.evidence.text == "odd noise"
    assert report.evidence.photos and report.evidence.photos[0].unverified is True
    assert report.evidence.audio is not None
    assert report.evidence.audio.descriptor == "rhythmic grinding noise"


# --- LLM infra is ready-for-key (activates on env, template without) ---------
def test_provider_disabled_without_key(monkeypatch) -> None:
    for name in ("LLM_API_KEY", "FIXFIRST_LLM_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    assert LLMProvider().enabled is False
    # With no provider enabled, the pipeline stays in template mode.
    report = run_diagnosis(IntakeRequest(category="vacuum_cleaner", text="it lost suction"))
    assert report.mode == "template"


def test_provider_activates_on_env_key(monkeypatch) -> None:
    monkeypatch.setenv("LLM_API_KEY", "sk-not-a-real-key")
    monkeypatch.setenv("LLM_API_BASE_URL", "https://example.test/v1")
    monkeypatch.setenv("LLM_MODEL", "some-model")
    cfg = LLMConfig.from_env()
    assert cfg.api_key == "sk-not-a-real-key"
    assert cfg.base_url == "https://example.test/v1"
    assert cfg.model == "some-model"
    assert LLMProvider().enabled is True


# --- real generate() over STUBBED httpx (no network, dummy key) --------------
def _stub_httpx_post(monkeypatch, *, content: str | None = None, raises: Exception | None = None):
    """Patch ``httpx.post`` in the provider module so generate() runs its real
    request/parse path with no network. ``content`` becomes the assistant
    message body; ``raises`` makes the call fail instead."""
    from fixfirst.explain import provider as prov

    class _Resp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"choices": [{"message": {"content": content}}]}

    def _post(*_a, **_k):
        if raises is not None:
            raise raises
        return _Resp()

    monkeypatch.setattr(prov.httpx, "post", _post)


def test_llm_path_over_stubbed_httpx_with_dummy_key(stub_ml, monkeypatch) -> None:
    # A real LLMProvider + dummy key; httpx stubbed to return valid JSON that
    # smuggles a bogus number and a non-whitelisted case id. The report must be
    # mode=="llm" yet keep code-injected numbers and only whitelisted ids.
    payload = json.dumps({
        "headline": "Likely a cleanable blockage",
        "summary": "Many similar cases were fixed with a simple clean.",
        "causes": [{"text": "Clogged filter", "supporting_case_ids": ["c2", "not-real"]}],
        "recommended_action_ids": ["vac_clean_filters"],
    })
    _stub_httpx_post(monkeypatch, content=payload)
    provider = LLMProvider(LLMConfig(api_key="sk-dummy", model="stub-model"))
    report = run_diagnosis(
        IntakeRequest(category="vacuum_cleaner", text="no suction"),
        provider=provider,
    )
    assert report.mode == "llm"
    # numbers injected by code from the (stubbed) model, not the LLM prose
    assert report.outcome.probabilities == {"fixed": 0.7, "repairable": 0.2, "end_of_life": 0.1}
    # unknown case-id citation dropped; whitelisted one kept
    assert report.candidate_causes[0].supporting_case_ids == ["c2"]
    assert any(s.action_id == "vac_clean_filters" for s in report.safe_steps)
    assert "not-real" not in json.dumps(report.model_dump())


def test_llm_httpx_error_falls_back_to_template(stub_ml, monkeypatch) -> None:
    import httpx

    _stub_httpx_post(monkeypatch, raises=httpx.ConnectError("no network"))
    provider = LLMProvider(LLMConfig(api_key="sk-dummy"))
    report = run_diagnosis(
        IntakeRequest(category="vacuum_cleaner", text="no suction"),
        provider=provider,
    )
    assert report.mode == "template"
    _assert_report_invariants(report)


def test_llm_malformed_http_body_falls_back_to_template(stub_ml, monkeypatch) -> None:
    _stub_httpx_post(monkeypatch, content="{ not valid json ]")
    provider = LLMProvider(LLMConfig(api_key="sk-dummy"))
    report = run_diagnosis(
        IntakeRequest(category="vacuum_cleaner", text="no suction"),
        provider=provider,
    )
    assert report.mode == "template"
    _assert_report_invariants(report)
