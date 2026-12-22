"""Unit tests for the strict LLM-draft validators (S5)."""

from __future__ import annotations

import json

from fixfirst.explain.validators import parse_and_validate

ALLOWED_CASES = {"c1", "c2"}
ALLOWED_ACTIONS = {"vac_clean_filters", "vac_empty_clear"}


def _draft(**over) -> str:
    base = {
        "headline": "h",
        "summary": "s",
        "causes": [{"text": "cause", "supporting_case_ids": ["c1"]}],
        "recommended_action_ids": ["vac_clean_filters"],
    }
    base.update(over)
    return json.dumps(base)


def test_valid_draft_passes() -> None:
    d = parse_and_validate(_draft(), allowed_case_ids=ALLOWED_CASES,
                           allowed_action_ids=ALLOWED_ACTIONS, allow_steps=True)
    assert d is not None
    assert d.recommended_action_ids == ["vac_clean_filters"]


def test_non_json_rejected() -> None:
    assert parse_and_validate("oops", allowed_case_ids=ALLOWED_CASES,
                              allowed_action_ids=ALLOWED_ACTIONS, allow_steps=True) is None


def test_none_rejected() -> None:
    assert parse_and_validate(None, allowed_case_ids=ALLOWED_CASES,
                              allowed_action_ids=ALLOWED_ACTIONS, allow_steps=True) is None


def test_unknown_action_id_rejected() -> None:
    d = parse_and_validate(_draft(recommended_action_ids=["ghost_action"]),
                           allowed_case_ids=ALLOWED_CASES,
                           allowed_action_ids=ALLOWED_ACTIONS, allow_steps=True)
    assert d is None


def test_steps_on_hard_stop_rejected() -> None:
    d = parse_and_validate(_draft(recommended_action_ids=["vac_clean_filters"]),
                           allowed_case_ids=ALLOWED_CASES,
                           allowed_action_ids=ALLOWED_ACTIONS, allow_steps=False)
    assert d is None


def test_unknown_case_ids_dropped_but_draft_kept() -> None:
    d = parse_and_validate(
        _draft(causes=[{"text": "c", "supporting_case_ids": ["c1", "nope", "c2"]}]),
        allowed_case_ids=ALLOWED_CASES, allowed_action_ids=ALLOWED_ACTIONS, allow_steps=True,
    )
    assert d is not None
    assert d.causes[0].supporting_case_ids == ["c1", "c2"]


def test_malformed_shape_rejected() -> None:
    assert parse_and_validate(json.dumps({"headline": 123}),
                              allowed_case_ids=ALLOWED_CASES,
                              allowed_action_ids=ALLOWED_ACTIONS, allow_steps=True) is None


def test_digit_in_summary_rejected() -> None:
    # Numbers are injected by code, never the LLM: a digit in prose => reject.
    d = parse_and_validate(_draft(summary="This fails in about 3 cases"),
                           allowed_case_ids=ALLOWED_CASES,
                           allowed_action_ids=ALLOWED_ACTIONS, allow_steps=True)
    assert d is None


def test_percent_in_headline_rejected() -> None:
    d = parse_and_validate(_draft(headline="80% likely a filter issue"),
                           allowed_case_ids=ALLOWED_CASES,
                           allowed_action_ids=ALLOWED_ACTIONS, allow_steps=True)
    assert d is None


def test_digit_in_cause_text_rejected() -> None:
    d = parse_and_validate(
        _draft(causes=[{"text": "seen in 2 similar repairs", "supporting_case_ids": ["c1"]}]),
        allowed_case_ids=ALLOWED_CASES, allowed_action_ids=ALLOWED_ACTIONS, allow_steps=True,
    )
    assert d is None


def test_number_free_prose_still_passes() -> None:
    d = parse_and_validate(
        _draft(headline="Likely a clogged filter",
               summary="Several similar cases point to a blocked filter."),
        allowed_case_ids=ALLOWED_CASES, allowed_action_ids=ALLOWED_ACTIONS, allow_steps=True,
    )
    assert d is not None
