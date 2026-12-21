"""The diagnosis spine (S5): intake → structured query → safety pre-gate →
retrieve → predict → explain → safety post-gate → report JSON.

Guarantees (tested in ``tests/test_pipeline.py``):
- Always returns a schema-valid :class:`DiagnosisReport`, even with no LLM, no
  model/index, and no photo/audio (template mode).
- All numbers are injected by code from retrieval/prediction; the LLM writes
  prose only and is never called for a DO_NOT_DIY (hard-stop) case.
- A DO_NOT_DIY report carries escalation text and NO safe steps / action_id.
- The post-gate can only escalate the verdict; if it escalates to DO_NOT_DIY
  the provisional steps are dropped and the report is re-rendered safely.
"""

from __future__ import annotations

import logging
import uuid

from fixfirst import help_data, ml_adapter
from fixfirst.evidence import build_evidence, build_query
from fixfirst.explain import template
from fixfirst.explain.provider import LLMProvider
from fixfirst.explain.validators import parse_and_validate
from fixfirst.media_adapter import MediaFindings
from fixfirst.safety import SafetyDecision, load_safety_knowledge, post_gate, pre_gate
from fixfirst.safety.registry import SafetyKnowledge
from fixfirst.safety.verdict import Verdict
from fixfirst.schema import (
    AudioEvidence,
    Cause,
    DiagnosisReport,
    Evidence,
    IntakeRequest,
    PhotoEvidence,
    Provenance,
)

logger = logging.getLogger("fixfirst.pipeline")


def _build_evidence_block(intake: IntakeRequest, media: MediaFindings | None) -> Evidence:
    """Summarise what the user supplied for the report. Findings are unverified."""
    photos: list[PhotoEvidence] = []
    audio: AudioEvidence | None = None
    if media is not None:
        for i, note in enumerate(media.photo_notes):
            photos.append(PhotoEvidence(label=f"photo {i + 1}", note=note))
        if media.audio_descriptor or media.audio_flags:
            audio = AudioEvidence(
                descriptor=media.audio_descriptor,
                note=", ".join(media.audio_flags),
            )
    return Evidence(text=intake.text or "", photos=photos, audio=audio)


def _report_text(headline: str, summary: str, causes, steps, escalation) -> str:
    parts = [headline, summary]
    parts += [c.text for c in causes]
    parts += [s.text for s in steps]
    parts += list(escalation)
    return "\n".join(p for p in parts if p)


def log_safety_events(
    pre: SafetyDecision, post: SafetyDecision, request_id: str
) -> list[dict[str, str]]:
    """Return safety_events records (rule_id + verdict + phase); no PII.

    Persistence to SQLite is a later S5 increment; for now records are logged
    and returned so callers/tests can assert on them.
    """
    records = pre.log_records() + post.log_records()
    for r in records:
        r["request_id"] = request_id
    logger.info("safety_events request_id=%s records=%s", request_id, records)
    return records


def run_diagnosis(
    intake: IntakeRequest,
    *,
    knowledge: SafetyKnowledge | None = None,
    provider: LLMProvider | None = None,
    request_id: str | None = None,
    mode_hint: str = "",
    media: MediaFindings | None = None,
) -> DiagnosisReport:
    knowledge = knowledge or load_safety_knowledge()
    provider = provider or LLMProvider()
    request_id = request_id or uuid.uuid4().hex

    evidence = build_evidence(intake)
    query = build_query(intake)

    # 1) pre-gate (deterministic, before any LLM)
    pre = pre_gate(evidence, knowledge)

    # 2) retrieve + predict (fallback-safe)
    retrieval = ml_adapter.retrieve(query, intake.category)
    prediction = ml_adapter.predict_outcome(query, intake.category)
    estimate = template.compute_outcome_estimate(prediction, retrieval)
    similar = template.to_similar_cases(retrieval)

    # 3) explain. The LLM is used only when DIY is allowed and it is enabled.
    allow_steps = pre.allow_diy
    mode = "demo" if mode_hint == "demo" else "template"
    causes: list[Cause]
    draft = None
    if allow_steps and provider.enabled:
        draft = _try_llm(provider, intake, pre, retrieval, knowledge, allow_steps)

    if draft is not None:
        mode = "llm"
        headline = draft.headline
        summary = draft.summary
        causes = [Cause(text=c.text, supporting_case_ids=c.supporting_case_ids) for c in draft.causes]
        steps = template.steps_from_action_ids(knowledge, intake.category, draft.recommended_action_ids)
        if not steps:  # LLM chose none -> fall back to curated defaults
            steps = template.select_safe_steps(knowledge, intake.category, allow_steps)
    else:
        headline, summary = template.template_prose(pre.verdict, intake.category, estimate, retrieval, pre)
        causes = template.derive_causes(retrieval)
        steps = template.select_safe_steps(knowledge, intake.category, allow_steps)

    # 4) post-gate on the produced text (escalate-only)
    report_text = _report_text(headline, summary, causes, steps, pre.escalation_messages)
    final = post_gate(pre, report_text, intake.category, knowledge)

    # 5) if the post-gate escalated to a hard stop, drop steps and re-render safely
    if not final.allow_diy:
        steps = []
        headline, summary = template.template_prose(
            Verdict.DO_NOT_DIY, intake.category, estimate, retrieval, final
        )
        if mode == "llm":
            mode = "template"  # we discarded the LLM's step-bearing draft

    escalation = final.escalation_messages if final.verdict is Verdict.DO_NOT_DIY else []
    log_safety_events(pre, final, request_id)

    report = DiagnosisReport(
        request_id=request_id,
        category=intake.category,
        mode=mode,  # type: ignore[arg-type]
        verdict=final.verdict.value,  # type: ignore[arg-type]
        emergency=final.emergency,
        headline=headline,
        summary=summary,
        outcome=estimate,
        similar_cases=similar,
        candidate_causes=causes,
        safe_steps=steps,
        escalation=escalation,
        help=help_data.get_help(intake.category),
        limitations=template.limitations(mode, estimate, retrieval),
        evidence=_build_evidence_block(intake, media),
        safety_rule_ids=final.fired_rules,
        provenance=Provenance(
            model_version=prediction.model_version,
            index_version=retrieval.index_version,
            data_stamp=prediction.data_stamp or retrieval.data_stamp,
        ),
    )
    return report


def _try_llm(provider, intake, pre, retrieval, knowledge, allow_steps):
    """Call the LLM and validate, retrying once. Returns a draft or None."""
    safe_actions = list(knowledge.actions_for(intake.category))
    messages = provider.build_prompt(
        category=intake.category,
        verdict=pre.verdict.value,
        allow_steps=allow_steps,
        retrieval=retrieval,
        safe_actions=safe_actions,
        user_text=intake.text,
        ocr_text=intake.ocr_text,
    )
    allowed_case_ids = retrieval.case_ids
    allowed_action_ids = {a.id for a in safe_actions}
    for attempt in range(2):
        raw = provider.generate(messages)
        draft = parse_and_validate(
            raw,
            allowed_case_ids=allowed_case_ids,
            allowed_action_ids=allowed_action_ids,
            allow_steps=allow_steps,
        )
        if draft is not None:
            return draft
        logger.info("LLM draft invalid (attempt %d); %s", attempt + 1,
                    "retrying" if attempt == 0 else "falling back to template")
    return None
