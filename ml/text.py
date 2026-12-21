"""Leakage masking for problem text (brief §8.2, S2 item 4).

The S1 leakage audit found outcome-describing phrases (``config.LEAKAGE_PHRASES``)
that are strongly class-correlated — e.g. "replaced" appears far more in ``fixed``
than ``end_of_life``. A model that reads these is partly cheating. We train and
evaluate BOTH with the raw text and with these phrases masked, and report the
delta honestly; neither version invents a number.

``mask_leakage`` replaces each phrase (whole-word, case-insensitive) with a neutral
``[redacted]`` token rather than deleting it, so surrounding context is preserved.
"""
from __future__ import annotations

import re

import pandas as pd

from . import config as C

_MASK_TOKEN = "[redacted]"


def _leakage_regex() -> re.Pattern:
    alts = sorted((re.escape(p) for p in C.LEAKAGE_PHRASES), key=len, reverse=True)
    return re.compile(r"\b(?:" + "|".join(alts) + r")\b", re.IGNORECASE)


_RX = _leakage_regex()


def mask_leakage(text: str) -> str:
    return _RX.sub(_MASK_TOKEN, text or "")


def mask_series(s: pd.Series) -> pd.Series:
    return s.fillna("").str.replace(_RX, _MASK_TOKEN, regex=True)


def prepare_text(df: pd.DataFrame, mask: bool) -> pd.Series:
    """Return the model-input text column, optionally with leakage phrases masked."""
    txt = df["problem"].fillna("")
    return mask_series(txt) if mask else txt
