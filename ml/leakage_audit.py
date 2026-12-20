"""S1 leakage audit (brief §8.2): does the PROBLEM text reveal the OUTCOME?

Problem text may describe the fix ("replaced the motor", "beyond repair"), which
would leak the label and inflate accuracy. We measure how often each leakage
phrase occurs overall and per outcome class, plus the share of rows containing
ANY leakage phrase per class. The masking decision is made in S2 using the eval
harness (accuracy with vs without masking).
"""
from __future__ import annotations

import re

import pandas as pd

from . import config as C


def _phrase_regex(phrases: list[str]) -> re.Pattern:
    alts = sorted((re.escape(p) for p in phrases), key=len, reverse=True)
    return re.compile(r"\b(?:" + "|".join(alts) + r")\b", re.IGNORECASE)


def audit(df: pd.DataFrame) -> dict:
    rx = _phrase_regex(C.LEAKAGE_PHRASES)
    text = df["problem"].fillna("")
    has_any = text.str.contains(rx)

    by_class = {}
    for outcome in C.OUTCOMES:
        mask = df["outcome"] == outcome
        n = int(mask.sum())
        leaked = int((mask & has_any).sum())
        by_class[outcome] = {
            "n": n,
            "rows_with_leakage": leaked,
            "pct": round(100 * leaked / n, 2) if n else 0.0,
        }

    per_phrase = []
    for p in C.LEAKAGE_PHRASES:
        prx = re.compile(r"\b" + re.escape(p) + r"\b", re.IGNORECASE)
        hit = text.str.contains(prx)
        row = {"phrase": p, "total": int(hit.sum())}
        for outcome in C.OUTCOMES:
            row[outcome] = int((hit & (df["outcome"] == outcome)).sum())
        per_phrase.append(row)
    per_phrase.sort(key=lambda r: r["total"], reverse=True)

    overall = int(has_any.sum())
    return {
        "overall_rows_with_leakage": overall,
        "overall_pct": round(100 * overall / len(df), 2) if len(df) else 0.0,
        "by_class": by_class,
        "per_phrase": per_phrase,
    }
