"""S1 cleaning pipeline: raw ORA CSV -> cleaned cases table.

Steps (brief §8.2):
  1. keep electrical/electronic rows (the eee file already is)
  2. map repair_status -> outcome; drop "Unknown"
  3. English proxy: keep English-speaking countries
  4. normalise + PII-scrub problem text; drop blank / too-short
  5. map product_category -> FixFirst category + tier
  6. drop exact duplicates
Returns a DataFrame and a dict of step-by-step row counts for the profile.
"""
from __future__ import annotations

import re

import pandas as pd

from . import config as C

_WS_RE = re.compile(r"\s+")


def _normalise_text(s: str) -> str:
    return _WS_RE.sub(" ", (s or "").replace("\r", " ").replace("\n", " ")).strip()


def load_raw() -> pd.DataFrame:
    return pd.read_csv(C.RAW_CSV, dtype=str, keep_default_na=False)


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    counts: dict[str, int] = {"raw": len(df)}

    # 2. outcome mapping; drop Unknown / unmapped
    df = df.copy()
    df["outcome"] = df["repair_status"].map(C.STATUS_MAP)
    df = df[df["outcome"].notna()]
    counts["after_outcome_map"] = len(df)

    # 3. English proxy via country
    df = df[df["country"].isin(C.ENGLISH_COUNTRIES)]
    counts["after_english_country"] = len(df)

    # 4. normalise + scrub + length filter
    prob = df["problem"].fillna("").map(_normalise_text).map(C.scrub_pii)
    df = df.assign(problem=prob, problem_len=prob.str.len())
    df = df[df["problem_len"] >= C.MIN_PROBLEM_LEN]
    counts["after_text_filter"] = len(df)

    # 5. category mapping + tier
    mapped = df["product_category"].map(C.map_category)
    df = df.assign(
        fixfirst_category=[m[0] for m in mapped],
        tier=[m[1] for m in mapped],
    )

    # 6. year + exact-duplicate drop (on the fields that define a case)
    df = df.assign(year=pd.to_numeric(df["year_of_manufacture"], errors="coerce").astype("Int64"))
    df = df.drop_duplicates(subset=["fixfirst_category", "problem", "outcome", "country"])
    counts["after_dedupe"] = len(df)

    out = df[[
        "id", "fixfirst_category", "tier", "product_category", "country",
        "year", "outcome", "repair_barrier_if_end_of_life", "event_date",
        "problem", "problem_len",
    ]].rename(columns={"repair_barrier_if_end_of_life": "barrier"}).reset_index(drop=True)
    counts["final"] = len(out)
    return out, counts
