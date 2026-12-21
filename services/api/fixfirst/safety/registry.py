"""Load the versioned YAML safety rules and safe-action library.

Rules and safe actions are *data*. Code in :mod:`fixfirst.safety.gates`
evaluates them; the LLM never sees or decides them. Loading is cached per
directory so the YAML is parsed once per process.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from fixfirst.safety.verdict import Verdict

# repo-root/kb  (registry.py -> safety -> fixfirst -> api -> services -> ROOT)
_DEFAULT_KB_DIR = Path(__file__).resolve().parents[4] / "kb"


@dataclass(frozen=True)
class SafetyRule:
    """One deterministic rule. A rule fires when it applies to the evidence's
    category AND (it has no triggers, or a text/flag trigger matches)."""

    id: str
    verdict: Verdict
    hazard: str
    emergency: bool
    applies_to: tuple[str, ...]
    any_text: tuple[str, ...]
    any_flag: tuple[str, ...]
    negations: tuple[str, ...]
    # DO_NOT_DIY rules carry `escalation`; CHECK_FIRST rules carry `reason`.
    escalation: str = ""
    reason: str = ""

    @property
    def has_triggers(self) -> bool:
        return bool(self.any_text or self.any_flag)


@dataclass(frozen=True)
class SafeAction:
    """A curated, device-unplugged-safe action. Only these may be recommended."""

    id: str
    text: str
    preconditions: tuple[str, ...] = ()
    stop_if: tuple[str, ...] = ()


@dataclass(frozen=True)
class SafetyKnowledge:
    rules: tuple[SafetyRule, ...]
    # category -> ordered safe actions (common actions appended to each category)
    safe_actions_by_category: dict[str, tuple[SafeAction, ...]]
    rules_version: int = 0
    actions_version: int = 0

    def actions_for(self, category: str) -> tuple[SafeAction, ...]:
        return self.safe_actions_by_category.get(category, ())

    def action_ids(self) -> set[str]:
        ids: set[str] = set()
        for actions in self.safe_actions_by_category.values():
            ids.update(a.id for a in actions)
        return ids

    def action_by_id(self, action_id: str) -> SafeAction | None:
        for actions in self.safe_actions_by_category.values():
            for a in actions:
                if a.id == action_id:
                    return a
        return None


def _as_tuple(value: object) -> tuple[str, ...]:
    if not value:
        return ()
    if isinstance(value, (list, tuple)):
        return tuple(str(v) for v in value)
    return (str(value),)


def _parse_rule(raw: dict) -> SafetyRule:
    verdict = Verdict(str(raw["verdict"]))
    return SafetyRule(
        id=str(raw["id"]),
        verdict=verdict,
        hazard=str(raw.get("hazard", "")),
        emergency=bool(raw.get("emergency", False)),
        applies_to=_as_tuple(raw.get("applies_to", ["all"])) or ("all",),
        any_text=_as_tuple((raw.get("match") or {}).get("any_text")),
        any_flag=_as_tuple((raw.get("match") or {}).get("any_flag")),
        negations=_as_tuple(raw.get("negations")),
        escalation=str(raw.get("escalation", "")).strip(),
        reason=str(raw.get("reason", "")).strip(),
    )


def _parse_action(raw: dict) -> SafeAction:
    return SafeAction(
        id=str(raw["id"]),
        text=str(raw["text"]).strip(),
        preconditions=_as_tuple(raw.get("preconditions")),
        stop_if=_as_tuple(raw.get("stop_if")),
    )


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    if not isinstance(data, dict):
        raise TypeError(f"{path} must be a mapping at the top level")
    return data


@lru_cache(maxsize=8)
def _load_cached(kb_dir: str) -> SafetyKnowledge:
    base = Path(kb_dir)
    rules_doc = _load_yaml(base / "safety_rules.yaml")
    actions_doc = _load_yaml(base / "safe_actions.yaml")

    rules = tuple(_parse_rule(r) for r in rules_doc.get("rules", []))
    _validate_rules(rules)

    common = tuple(_parse_action(a) for a in actions_doc.get("common", []))
    by_category: dict[str, tuple[SafeAction, ...]] = {}
    for key, raw_actions in actions_doc.items():
        if key in {"version", "common"}:
            continue
        cat_actions = tuple(_parse_action(a) for a in (raw_actions or []))
        by_category[str(key)] = cat_actions + common

    _validate_actions(by_category)

    return SafetyKnowledge(
        rules=rules,
        safe_actions_by_category=by_category,
        rules_version=int(rules_doc.get("version", 0)),
        actions_version=int(actions_doc.get("version", 0)),
    )


def _validate_rules(rules: tuple[SafetyRule, ...]) -> None:
    seen: set[str] = set()
    for r in rules:
        if r.id in seen:
            raise ValueError(f"duplicate safety rule id: {r.id}")
        seen.add(r.id)
        # A DO_NOT_DIY rule must carry escalation text (never DIY steps).
        if r.verdict is Verdict.DO_NOT_DIY and not r.escalation:
            raise ValueError(f"DO_NOT_DIY rule {r.id} must have escalation text")


def _validate_actions(by_category: dict[str, tuple[SafeAction, ...]]) -> None:
    # Common actions legitimately repeat across categories; only ids *within* a
    # category must be unique.
    for cat, actions in by_category.items():
        local: set[str] = set()
        for a in actions:
            if a.id in local:
                raise ValueError(f"duplicate action id {a.id} in category {cat}")
            local.add(a.id)


def load_safety_knowledge(kb_dir: str | os.PathLike[str] | None = None) -> SafetyKnowledge:
    """Load (and cache) the safety rules + safe-action library.

    `kb_dir` defaults to the repo's ``kb/`` directory, or ``$FIXFIRST_KB_DIR``.
    """

    if kb_dir is None:
        kb_dir = os.environ.get("FIXFIRST_KB_DIR", str(_DEFAULT_KB_DIR))
    return _load_cached(str(Path(kb_dir).resolve()))
