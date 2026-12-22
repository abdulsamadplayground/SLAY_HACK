"""Strict validators for the LLM draft (brief §9.5).

Reject (→ None, caller retries once then falls back to template) if:
- the output is not valid JSON / not the :class:`LLMDraft` shape;
- any ``supporting_case_id`` is not in the retrieved set;
- any ``recommended_action_id`` is not in the safe-action library for the
  category; or
- the verdict is DO_NOT_DIY but the draft recommends any action (hard stops
  carry escalation only — no action_id).

On an otherwise-valid draft, unknown case-id citations are dropped from each
cause (keeping the prose) rather than failing the whole draft.
"""

from __future__ import annotations

import json
import logging
import re

from pydantic import ValidationError

from fixfirst.schema import LLMCause, LLMDraft

logger = logging.getLogger("fixfirst.explain.validators")

# Numbers (probabilities, counts, percentages) are injected by code, never by the
# LLM. Any digit or percent sign in LLM-authored prose means the draft broke that
# contract — reject it so the pipeline falls back to the template.
_NUMERIC_RE = re.compile(r"[0-9%]")


def parse_and_validate(
    raw_text: str | None,
    *,
    allowed_case_ids: set[str],
    allowed_action_ids: set[str],
    allow_steps: bool,
) -> LLMDraft | None:
    if not raw_text:
        return None
    try:
        data = json.loads(raw_text)
    except (json.JSONDecodeError, TypeError) as exc:
        logger.info("LLM draft not JSON: %s", exc)
        return None
    try:
        draft = LLMDraft.model_validate(data)
    except ValidationError as exc:
        logger.info("LLM draft failed schema: %s", exc)
        return None

    # Numbers are injected by code, never by the LLM (non-negotiable). Reject any
    # draft whose LLM-authored prose (headline, summary, cause text) contains a
    # digit or percent sign; the caller retries once then uses the template.
    for field in (draft.headline, draft.summary, *(c.text for c in draft.causes)):
        if field and _NUMERIC_RE.search(field):
            logger.info("LLM draft prose contains a number; rejecting for template fallback")
            return None

    # Hard stop: no steps may be recommended.
    if not allow_steps and draft.recommended_action_ids:
        logger.info("LLM recommended steps on a no-steps (DO_NOT_DIY) case; rejecting")
        return None

    # Every recommended action id must be in the library for this category.
    for aid in draft.recommended_action_ids:
        if aid not in allowed_action_ids:
            logger.info("LLM referenced unknown action_id %r; rejecting", aid)
            return None

    # Drop unknown case-id citations (keep the cause prose).
    cleaned_causes: list[LLMCause] = []
    for cause in draft.causes:
        kept = [cid for cid in cause.supporting_case_ids if cid in allowed_case_ids]
        cleaned_causes.append(LLMCause(text=cause.text, supporting_case_ids=kept))
    draft.causes = cleaned_causes
    return draft
