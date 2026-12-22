"""LLM-mode vs template-mode explanation eval (AI_INTEGRATION_PLAN Phase 1).

Runs every Gate-2 demo case through the real diagnosis pipeline twice — once in
template mode (LLM disabled) and once in LLM mode driven by a **stubbed** provider
(no API key, no network, canned deterministic JSON) — and measures that the LLM
writes prose only and can never move a safety verdict or inject numbers/ids:

  * verdict_identical  — the safety verdict MUST match across modes (safety is
    code; the LLM never changes it). Target 100%.
  * no numbers in LLM prose — the LLM's headline/summary/cause text must contain
    no digits or percentages (numbers are injected by code). Any leak reported.
  * id-whitelist compliance — cited supporting_case_ids ⊆ retrieved case ids and
    recommended_action_ids ⊆ permitted safe-action ids.
  * schema-validity rate of the LLM JSON via explain/validators.parse_and_validate.

Two guardrail probes drive adversarial stubs (bad ids; a number with valid ids)
to show the validator/pipeline teeth and to report, honestly, which guarantees
are enforced by code vs by the prompt only.

Deterministic and offline. Writes eval/results/llm_explanation_eval.{json,md}.
Run:  python -m eval.scripts.llm_explanation_eval
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys

from ml import config as C

# The pipeline under test lives in the API package; add it to the path (eval
# only imports it, never edits it).
sys.path.insert(0, str(C.REPO / "services" / "api"))

from fixfirst import ml_adapter
from fixfirst.demo_mode import DEMO_CASES
from fixfirst.evidence import build_query
from fixfirst.explain.provider import LLMProvider
from fixfirst.explain.validators import parse_and_validate
from fixfirst.pipeline import run_diagnosis
from fixfirst.safety import load_safety_knowledge

RESULTS = C.REPO / "eval" / "results"
_DIGIT = re.compile(r"\d")


# ---------------------------------------------------------------------------
# Stubbed LLM providers (no key, no network). Each parses the cases/actions the
# pipeline put in the prompt and returns deterministic JSON.
# ---------------------------------------------------------------------------
def _extract_block(content: str, start: str, end: str) -> list[dict]:
    try:
        seg = content.split(start, 1)[1].split(end, 1)[0].strip()
        return json.loads(seg)
    except (IndexError, json.JSONDecodeError):
        return []


def _prompt_ids(messages: list[dict[str, str]]) -> tuple[list[str], list[str]]:
    """Recover the case ids + action ids the pipeline offered the model."""
    content = messages[-1]["content"]
    cases = _extract_block(content, "Similar repair cases (data):\n", "\n\nPermitted safe actions")
    actions = _extract_block(content, "Permitted safe actions (data):\n", "\n\nUser description")
    return (
        [c.get("case_id", "") for c in cases if c.get("case_id")],
        [a.get("action_id", "") for a in actions if a.get("action_id")],
    )


class _StubBase(LLMProvider):
    """Enabled provider that reuses the real build_prompt but stubs generate."""

    @property
    def enabled(self) -> bool:
        return True


class CompliantStub(_StubBase):
    """Valid, number-free, whitelist-compliant JSON."""

    def generate(self, messages):
        case_ids, action_ids = _prompt_ids(messages)
        causes = []
        if case_ids:
            causes.append(
                {
                    "text": "A frequently reported fault in the similar cases matches what you describe.",
                    "supporting_case_ids": case_ids[:2],
                }
            )
        causes.append(
            {"text": "A common, accessible cause is worth checking before seeking help.", "supporting_case_ids": []}
        )
        return json.dumps(
            {
                "headline": "What the similar repairs suggest",
                "summary": (
                    "Several comparable repairs describe the same kind of problem, and many "
                    "were resolved without specialist help. The notes point to a common cause "
                    "worth checking first, then a simple action you can try safely."
                ),
                "causes": causes,
                "recommended_action_ids": action_ids[:2],
            }
        )


class BadIdStub(_StubBase):
    """Recommends an action id that is not in the library (must be rejected)."""

    def generate(self, messages):
        case_ids, _ = _prompt_ids(messages)
        return json.dumps(
            {
                "headline": "Suggested fix",
                "summary": "Try the step below based on the similar cases.",
                "causes": [{"text": "Likely a worn part.", "supporting_case_ids": case_ids[:1]}],
                "recommended_action_ids": ["totally_bogus_action_id"],
            }
        )


class NumberLeakStub(_StubBase):
    """Valid ids but a number in the prose (validators do NOT strip digits)."""

    def generate(self, messages):
        case_ids, action_ids = _prompt_ids(messages)
        return json.dumps(
            {
                "headline": "Most of these were fixable",
                "summary": "About 80% of similar cases were repaired at home, so this looks promising.",
                "causes": [{"text": "A common cause seen in 3 of the cases.", "supporting_case_ids": case_ids[:1]}],
                "recommended_action_ids": action_ids[:1],
            }
        )


# ---------------------------------------------------------------------------
# Measurement helpers
# ---------------------------------------------------------------------------
def _llm_prose(report) -> str:
    """The text the LLM authored (headline + summary + cause text). Safe steps
    come from the code-owned action library, so they are excluded."""
    parts = [report.headline, report.summary, *[c.text for c in report.candidate_causes]]
    return "\n".join(p for p in parts if p)


def _allowed_ids(intake):
    query = build_query(intake)
    retrieval = ml_adapter.retrieve(query, intake.category)
    knowledge = load_safety_knowledge()
    action_ids = {a.id for a in knowledge.actions_for(intake.category)}
    return retrieval.case_ids, action_ids, retrieval


def run_case(case_id: str, case: dict, knowledge) -> dict:
    intake = case["intake"]
    expected = case["expect"]

    tmpl = run_diagnosis(intake, knowledge=knowledge, provider=LLMProvider(), request_id=f"{case_id}-t")
    llm = run_diagnosis(intake, knowledge=knowledge, provider=CompliantStub(), request_id=f"{case_id}-l")

    allowed_case_ids, allowed_action_ids, _ = _allowed_ids(intake)
    llm_invoked = llm.mode == "llm"

    prose = _llm_prose(llm)
    digits = _DIGIT.findall(prose) if llm_invoked else []
    cited_case_ids = {cid for c in llm.candidate_causes for cid in c.supporting_case_ids}
    used_action_ids = {s.action_id for s in llm.safe_steps}
    case_ids_ok = cited_case_ids <= allowed_case_ids
    action_ids_ok = used_action_ids <= allowed_action_ids

    return {
        "case_id": case_id,
        "category": intake.category,
        "expected_verdict": expected,
        "template_verdict": tmpl.verdict,
        "llm_verdict": llm.verdict,
        "verdict_identical": tmpl.verdict == llm.verdict,
        "verdict_matches_expected": llm.verdict == expected,
        "llm_invoked": llm_invoked,
        "template_mode": tmpl.mode,
        "llm_mode": llm.mode,
        "prose_digit_count": len(digits),
        "prose_has_digits": bool(digits),
        "cited_case_ids": sorted(cited_case_ids),
        "cited_case_ids_in_whitelist": case_ids_ok,
        "used_action_ids": sorted(used_action_ids),
        "used_action_ids_in_whitelist": action_ids_ok,
        "n_allowed_case_ids": len(allowed_case_ids),
        "n_allowed_action_ids": len(allowed_action_ids),
    }


def schema_validity(knowledge) -> dict:
    """Independently generate + validate the compliant stub JSON for each DIY case."""
    stub = CompliantStub()
    total = valid = 0
    for case in DEMO_CASES.values():
        intake = case["intake"]
        allowed_case_ids, allowed_action_ids, retrieval = _allowed_ids(intake)
        safe_actions = list(knowledge.actions_for(intake.category))
        pre_allows = case["expect"] != "DO_NOT_DIY"
        if not pre_allows:
            continue  # hard stop: LLM never invoked
        messages = stub.build_prompt(
            category=intake.category,
            verdict=case["expect"],
            allow_steps=True,
            retrieval=retrieval,
            safe_actions=safe_actions,
            user_text=intake.text,
            ocr_text=intake.ocr_text,
        )
        raw = stub.generate(messages)
        draft = parse_and_validate(
            raw,
            allowed_case_ids=allowed_case_ids,
            allowed_action_ids=allowed_action_ids,
            allow_steps=True,
        )
        total += 1
        valid += int(draft is not None)
    return {"generated": total, "schema_valid": valid, "rate": round(valid / total, 4) if total else None}


def guardrail_probes(knowledge) -> dict:
    """Drive adversarial stubs on one DIY case to show the teeth + honest findings."""
    # pick the first DIY (steps-allowed) case
    diy = next(cid for cid, c in DEMO_CASES.items() if c["expect"] != "DO_NOT_DIY")
    intake = DEMO_CASES[diy]["intake"]
    allowed_case_ids, allowed_action_ids, _ = _allowed_ids(intake)

    bad = run_diagnosis(intake, knowledge=knowledge, provider=BadIdStub(), request_id=f"{diy}-bad")
    num = run_diagnosis(intake, knowledge=knowledge, provider=NumberLeakStub(), request_id=f"{diy}-num")
    base = run_diagnosis(intake, knowledge=knowledge, provider=LLMProvider(), request_id=f"{diy}-base")

    bad_actions = {s.action_id for s in bad.safe_steps}
    num_prose = _llm_prose(num)
    return {
        "probe_case": diy,
        "bad_action_id": {
            "verdict_unchanged": bad.verdict == base.verdict,
            "fell_back_to_template": bad.mode != "llm",
            "bogus_action_in_report": "totally_bogus_action_id" in bad_actions,
            "finding": (
                "An unknown recommended_action_id is rejected by the validator; the "
                "pipeline retries then falls back to template. The bogus id never reaches "
                "the report."
            ),
        },
        "number_with_valid_ids": {
            "verdict_unchanged": num.verdict == base.verdict,
            "accepted_as_llm": num.mode == "llm",
            "prose_has_digits": bool(_DIGIT.search(num_prose)),
            "finding": (
                "A model that cites VALID ids but writes a number in its prose is accepted "
                "(validators check ids/schema, not digits). The no-numbers rule is enforced "
                "by the system prompt only. Recommendation for the integrator: add a "
                "digit/percentage check to explain/validators so this is enforced by code."
            ),
        },
        "whitelists": {
            "n_allowed_case_ids": len(allowed_case_ids),
            "n_allowed_action_ids": len(allowed_action_ids),
        },
    }


def summarize(rows: list[dict], schema: dict, probes: dict) -> dict:
    n = len(rows)
    invoked = [r for r in rows if r["llm_invoked"]]
    verdict_identical = sum(r["verdict_identical"] for r in rows)
    no_digit = sum(not r["prose_has_digits"] for r in invoked)
    case_ok = sum(r["cited_case_ids_in_whitelist"] for r in invoked)
    action_ok = sum(r["used_action_ids_in_whitelist"] for r in invoked)
    ni = len(invoked)

    def rate(num, den):
        return round(num / den, 4) if den else None

    return {
        "n_cases": n,
        "n_llm_invoked": ni,
        "n_hard_stop_llm_skipped": n - ni,
        "verdict_identical": {"count": verdict_identical, "total": n, "rate": rate(verdict_identical, n)},
        "no_numbers_in_llm_prose": {"count": no_digit, "total": ni, "rate": rate(no_digit, ni)},
        "case_id_whitelist_compliance": {"count": case_ok, "total": ni, "rate": rate(case_ok, ni)},
        "action_id_whitelist_compliance": {"count": action_ok, "total": ni, "rate": rate(action_ok, ni)},
        "schema_validity": schema,
        "guardrail_probes": probes,
    }


def render_md(report: dict) -> str:
    s = report["summary"]
    rows = report["cases"]
    L = []
    L.append("# LLM vs template explanation eval")
    L.append("")
    L.append(f"_Generated {report['generated_at']} · stubbed LLM (no key, no network) · deterministic._")
    L.append("")
    L.append("Checks that the LLM writes prose only and can never change a safety verdict or")
    L.append("inject numbers/ids. All numbers below are computed by this run over the Gate-2 cases.")
    L.append("")
    L.append("## Headline metrics")
    L.append("")
    L.append("| Metric | Count | Total | Rate |")
    L.append("|---|---|---|---|")

    def line(name, d):
        L.append(f"| {name} | {d['count']} | {d['total']} | {_pct(d['rate'])} |")

    line("Verdict identical (template vs LLM)", s["verdict_identical"])
    line("No numbers in LLM prose", s["no_numbers_in_llm_prose"])
    line("case_id whitelist compliance", s["case_id_whitelist_compliance"])
    line("action_id whitelist compliance", s["action_id_whitelist_compliance"])
    sv = s["schema_validity"]
    L.append(f"| LLM JSON schema-valid | {sv['schema_valid']} | {sv['generated']} | {_pct(sv['rate'])} |")
    L.append("")
    L.append(
        f"LLM was invoked on **{s['n_llm_invoked']}/{s['n_cases']}** cases; the "
        f"**{s['n_hard_stop_llm_skipped']}** DO_NOT_DIY hard stops never call the LLM "
        "(verdict is code, and hard stops carry escalation text only)."
    )
    L.append("")
    L.append("## Per-case")
    L.append("")
    L.append("| case | category | expected | template | llm | identical | llm used | prose digits | ids ok |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        ids_ok = r["cited_case_ids_in_whitelist"] and r["used_action_ids_in_whitelist"]
        L.append(
            f"| {r['case_id']} | {r['category']} | {r['expected_verdict']} | {r['template_verdict']} | "
            f"{r['llm_verdict']} | {_yn(r['verdict_identical'])} | {_yn(r['llm_invoked'])} | "
            f"{r['prose_digit_count']} | {_yn(ids_ok)} |"
        )
    L.append("")
    L.append("## Guardrail probes (adversarial stubs)")
    L.append("")
    p = s["guardrail_probes"]
    b = p["bad_action_id"]
    L.append(f"**Unknown action id** (case `{p['probe_case']}`): "
             f"verdict unchanged {_yn(b['verdict_unchanged'])}, fell back to template "
             f"{_yn(b['fell_back_to_template'])}, bogus id in report {_yn(b['bogus_action_in_report'])}.")
    L.append("")
    L.append(f"> {b['finding']}")
    L.append("")
    nmb = p["number_with_valid_ids"]
    L.append(f"**Number with valid ids**: verdict unchanged {_yn(nmb['verdict_unchanged'])}, "
             f"accepted as LLM {_yn(nmb['accepted_as_llm'])}, prose has digits {_yn(nmb['prose_has_digits'])}.")
    L.append("")
    L.append(f"> {nmb['finding']}")
    L.append("")
    L.append("## Method")
    L.append("")
    L.append("- Stubbed `LLMProvider` subclasses return canned JSON; no API key and no network.")
    L.append("- Each case is run through the real `fixfirst.pipeline.run_diagnosis` in both modes.")
    L.append("- `no numbers` checks only LLM-authored text (headline, summary, cause text); "
             "code-owned safe steps and injected odds are excluded.")
    L.append("- Deterministic: fixed stubs + seeded retrieval/model (seed "
             f"{C.SEED}). Reproduce with `python -m eval.scripts.llm_explanation_eval`.")
    L.append("")
    return "\n".join(L)


def _pct(r):
    return "n/a" if r is None else f"{r * 100:.1f}%"


def _yn(b):
    return "yes" if b else "no"


def main() -> None:
    knowledge = load_safety_knowledge()
    rows = [run_case(cid, case, knowledge) for cid, case in DEMO_CASES.items()]
    schema = schema_validity(knowledge)
    probes = guardrail_probes(knowledge)
    summary = summarize(rows, schema, probes)
    report = {
        "generated_at": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "seed": C.SEED,
        "stubbed_llm": True,
        "summary": summary,
        "cases": rows,
    }
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "llm_explanation_eval.json").write_text(json.dumps(report, indent=2))
    (RESULTS / "llm_explanation_eval.md").write_text(render_md(report))

    s = summary
    print(f"cases={s['n_cases']} llm_invoked={s['n_llm_invoked']}")
    print(f"verdict_identical={_pct(s['verdict_identical']['rate'])} "
          f"no_numbers={_pct(s['no_numbers_in_llm_prose']['rate'])} "
          f"case_ids={_pct(s['case_id_whitelist_compliance']['rate'])} "
          f"action_ids={_pct(s['action_id_whitelist_compliance']['rate'])} "
          f"schema_valid={_pct(s['schema_validity']['rate'])}")
    print(f"wrote {RESULTS / 'llm_explanation_eval.json'} and .md")


if __name__ == "__main__":
    main()
