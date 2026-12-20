"""Unit tests for the S1 cleaning pipeline (ml.clean)."""
from __future__ import annotations

import pandas as pd

from ml import config as C
from ml.clean import clean

COLS = [
    "id", "country", "product_category", "year_of_manufacture",
    "repair_status", "repair_barrier_if_end_of_life", "event_date", "problem",
]


def _row(**kw):
    base = {
        "id": "x", "country": "GBR", "product_category": "Vacuum",
        "year_of_manufacture": "2018", "repair_status": "Fixed",
        "repair_barrier_if_end_of_life": "", "event_date": "2024-01-01",
        "problem": "loses suction after a few minutes of use",
    }
    base.update(kw)
    return base


def _df(rows):
    return pd.DataFrame(rows, columns=COLS)


def test_outcome_mapping_and_unknown_dropped():
    df = _df([
        _row(id="1", repair_status="Fixed"),
        _row(id="2", repair_status="End of life"),
        _row(id="3", repair_status="Repairable"),
        _row(id="4", repair_status="Unknown"),
    ])
    out, counts = clean(df)
    assert set(out["outcome"]) == {"fixed", "end_of_life", "repairable"}
    assert (out["outcome"] == "fixed").sum() == 1
    assert "4" not in set(out["id"])  # Unknown dropped
    assert counts["raw"] == 4


def test_non_english_country_dropped():
    df = _df([_row(id="1", country="GBR"), _row(id="2", country="DEU")])
    out, _ = clean(df)
    assert set(out["id"]) == {"1"}


def test_short_text_dropped():
    df = _df([_row(id="1", problem="short"), _row(id="2")])
    out, _ = clean(df)
    assert set(out["id"]) == {"2"}


def test_pii_scrubbed():
    df = _df([_row(problem="motor dead, email me at a.b@example.com or 0123 456 7890 ok")])
    out, _ = clean(df)
    text = out.iloc[0]["problem"]
    assert "@example.com" not in text
    assert "[email]" in text and "[phone]" in text


def test_category_mapping_and_tier():
    df = _df([
        _row(id="1", product_category="Vacuum"),
        _row(id="2", product_category="Coffee maker"),
        _row(id="3", product_category="Lamp"),
        _row(id="4", product_category="Laptop"),
    ])
    out, _ = clean(df)
    m = dict(zip(out["id"], out["fixfirst_category"]))
    assert m["1"] == "vacuum_cleaner"
    assert m["2"] == "small_kitchen_appliance"
    assert m["3"] == "lamp"
    assert m["4"] == "generic"
    assert dict(zip(out["id"], out["tier"]))["4"] == "generic"


def test_exact_duplicates_dropped():
    df = _df([_row(id="1"), _row(id="2")])  # identical except id
    out, _ = clean(df)
    assert len(out) == 1


def test_all_outcomes_are_valid_labels():
    df = _df([_row(repair_status=s) for s in C.STATUS_MAP])
    out, _ = clean(df)
    assert set(out["outcome"]).issubset(set(C.OUTCOMES))
