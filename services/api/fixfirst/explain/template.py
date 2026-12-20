"""Deterministic report parts + the no-LLM template prose.

Everything numeric is computed here from retrieval/prediction output, so the
report is fully valid with no LLM. The pipeline reuses these helpers to fill
the numeric/structural fields even when the LLM writes the prose.
"""

from __future__ import annotations

from fixfirst.ml_adapter import OutcomePrediction, RetrievalResult
from fixfirst.safety.gates import SafetyDecision
from fixfirst.safety.registry import SafetyKnowledge
from fixfirst.safety.verdict import Verdict
from fixfirst.schema import Cause, OutcomeEstimate, SafeStep, SimilarCase

# Minimum retrieved sample before we show similar-case odds (else abstain).
MIN_SAMPLE_FOR_ODDS = 5
_OUTCOMES = ("fixed", "repairable", "end_of_life")
_OUTCOME_WORDS = {
    "fixed": "were successfully fixed",
    "repairable": "were judged repairable",
    "end_of_life": "reached end of life",
}
_VERDICT_LEAD = {
    Verdict.SAFE_TO_TRY: "There are some safe checks you can try yourself.",
    Verdict.CHECK_FIRST: "Please check a few things first, with the device unplugged.",
    Verdict.DO_NOT_DIY: "Please do not attempt a DIY repair on this one.",
}


def compute_outcome_estimate(
    prediction: OutcomePrediction, retrieval: RetrievalResult
) -> OutcomeEstimate:
    if not prediction.abstained and prediction.probabilities:
        return OutcomeEstimate(
            abstained=False,
            calibrated=prediction.calibrated,
            basis="model",
            sample_size=prediction.sample_size or retrieval.sample_size,
            probabilities=dict(prediction.probabilities),
            note="Calibrated model estimate." if prediction.calibrated
            else "Model estimate (not yet calibrated).",
        )

    total = sum(retrieval.outcome_counts.get(o, 0) for o in _OUTCOMES)
    if retrieval.sample_size >= MIN_SAMPLE_FOR_ODDS and total > 0:
        probs = {o: retrieval.outcome_counts.get(o, 0) / total for o in _OUTCOMES}
        return OutcomeEstimate(
            abstained=False,
            calibrated=False,
            basis="similar_cases",
            sample_size=retrieval.sample_size,
            probabilities=probs,
            note="Frequencies among similar real repair cases, not a calibrated model.",
        )

    return OutcomeEstimate(
        abstained=True,
        basis="none",
        sample_size=retrieval.sample_size,
        note="Not enough similar cases to estimate the outcome yet.",
    )


def to_similar_cases(retrieval: RetrievalResult, limit: int = 10) -> list[SimilarCase]:
    return [
        SimilarCase(
            case_id=c.case_id,
            snippet=c.snippet,
            category=c.category,
            country=c.country,
            year=c.year,
            outcome=c.outcome,  # type: ignore[arg-type]
            barrier=c.barrier,
            similarity=round(c.similarity, 4),
        )
        for c in retrieval.cases[:limit]
    ]


def derive_causes(retrieval: RetrievalResult, limit: int = 3) -> list[Cause]:
    """Group retrieved cases by repair barrier and cite the supporting case ids."""
    by_barrier: dict[str, list[str]] = {}
    for c in retrieval.cases:
        barrier = (c.barrier or "").strip()
        if not barrier:
            continue
        by_barrier.setdefault(barrier, []).append(c.case_id)
    ranked = sorted(by_barrier.items(), key=lambda kv: len(kv[1]), reverse=True)
    causes: list[Cause] = []
    for barrier, ids in ranked[:limit]:
        causes.append(
            Cause(
                text=f"Similar cases often involved: {barrier}.",
                supporting_case_ids=ids[:5],
            )
        )
    return causes


def select_safe_steps(
    knowledge: SafetyKnowledge, category: str, allow_steps: bool, limit: int = 6
) -> list[SafeStep]:
    if not allow_steps:
        return []  # DO_NOT_DIY: no steps, ever
    actions = knowledge.actions_for(category)
    return [
        SafeStep(
            action_id=a.id,
            text=a.text,
            preconditions=list(a.preconditions),
            stop_if=list(a.stop_if),
        )
        for a in actions[:limit]
    ]


def steps_from_action_ids(
    knowledge: SafetyKnowledge, category: str, action_ids: list[str]
) -> list[SafeStep]:
    """Resolve LLM-recommended action_ids to curated step text (code-owned)."""
    out: list[SafeStep] = []
    seen: set[str] = set()
    for aid in action_ids:
        if aid in seen:
            continue
        action = knowledge.action_by_id(aid)
        if action is None:
            continue
        seen.add(aid)
        out.append(
            SafeStep(
                action_id=action.id,
                text=action.text,
                preconditions=list(action.preconditions),
                stop_if=list(action.stop_if),
            )
        )
    return out


def template_prose(
    verdict: Verdict,
    category: str,
    estimate: OutcomeEstimate,
    retrieval: RetrievalResult,
    decision: SafetyDecision,
) -> tuple[str, str]:
    """Deterministic (headline, summary) with no numbers in the prose."""
    nice_cat = category.replace("_", " ")
    headline = _VERDICT_LEAD[verdict]

    sentences: list[str] = []
    if verdict is Verdict.DO_NOT_DIY:
        sentences.append(
            f"Based on what you described about your {nice_cat}, this shows signs "
            "of a hazard that is not safe to repair yourself."
        )
    elif verdict is Verdict.CHECK_FIRST:
        sentences.append(
            f"Your {nice_cat} has symptoms that are usually minor but worth "
            "checking carefully before you use it again."
        )
    else:
        sentences.append(
            f"Your {nice_cat} shows the kind of everyday fault that is often "
            "worth a few safe checks at home."
        )

    if not estimate.abstained and retrieval.cases:
        lead = max(estimate.probabilities or {}, key=(estimate.probabilities or {}).get)  # type: ignore[arg-type]
        sentences.append(
            f"Among similar real repair records, the most common outcome for faults "
            f"like this is that they {_OUTCOME_WORDS.get(lead, 'varied')}."
        )
    else:
        sentences.append(
            "There aren't enough closely matching repair records yet to estimate "
            "the likely outcome, so treat this as indicative only."
        )
    return headline, " ".join(sentences)


def limitations(mode: str, estimate: OutcomeEstimate, retrieval: RetrievalResult) -> list[str]:
    out = [
        (
            "Safety screening uses deterministic keyword rules, so it depends on how "
            "the fault is described; when unsure it errs toward caution."
        ),
        "This is guidance from real repair records, not a certified inspection.",
    ]
    if estimate.abstained:
        out.append("Outcome odds are withheld because too few similar cases were found.")
    elif estimate.basis == "similar_cases":
        out.append(
            "Outcome odds are raw frequencies among similar cases, not a calibrated model."
        )
    if not retrieval.cases:
        out.append("No similar cases were available in this environment (model not loaded).")
    if mode == "template":
        out.append("Written in template mode (no language model was used).")
    return out
