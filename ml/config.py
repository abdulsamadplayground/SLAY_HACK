"""S1 configuration — values chosen from EDA on ORA v0.3 (aggregate 202607, eee).

Thresholds and category maps are decisions, not guesses: see docs/decisions.md (ADR-10)
and docs/data-profile.md. Change here, re-run `python -m ml.ingest`, re-record.
"""
from __future__ import annotations

import re
from pathlib import Path

# --- paths ---
REPO = Path(__file__).resolve().parents[1]
RAW_CSV = REPO / "data" / "raw" / "OpenRepairData_v0.3_aggregate_202607_eee.csv"
CLEANED_DIR = REPO / "data" / "cleaned"
CLEANED_PARQUET = CLEANED_DIR / "cases.parquet"
PROFILE_MD = REPO / "docs" / "data-profile.md"

# S2 model/index artefacts (gitignored; regenerate with `make train`).
WEIGHTS_DIR = REPO / "weights"
HF_CACHE_DIR = REPO / ".hf_cache"          # sentence-transformers / HF model cache
EMB_CACHE_DIR = WEIGHTS_DIR / "embeddings"  # cached case embeddings (.npy)
MODELS_DIR = WEIGHTS_DIR / "models"         # pickled classifiers + calibrators
INDEX_DIR = WEIGHTS_DIR / "index"           # retrieval index artefacts

DATA_VERSION = "ORA v0.3 aggregate_202607 eee"

# --- outcome mapping (the prediction target) ---
# Raw repair_status -> one of three outcome classes. "Unknown" is dropped.
STATUS_MAP = {
    "Fixed": "fixed",
    "Repairable": "repairable",
    "End of life": "end_of_life",
}
OUTCOMES = ("fixed", "repairable", "end_of_life")

# --- English proxy ---
# ORA v0.3 has no language column; problem text is in the event's language.
# We use country as an English proxy for the MVP so that TF-IDF baselines are
# clean and retrieved snippets shown to users are readable English.
# Multilingual retrieval is a Could (brief §4.2).
ENGLISH_COUNTRIES = {"GBR", "USA", "CAN", "NZL", "AUS", "IRL"}

# --- category taxonomy ---
# Map ORA product_category -> FixFirst category. Deep + optional-deep get full
# support; everything else is served as generic (lower confidence).
DEEP_CATEGORY_MAP = {
    "Vacuum": "vacuum_cleaner",
    "Power tool": "power_tool",
    "Coffee maker": "small_kitchen_appliance",
    "Kettle": "small_kitchen_appliance",
    "Toaster": "small_kitchen_appliance",
    "Food processor": "small_kitchen_appliance",
    "Small kitchen item": "small_kitchen_appliance",
}
OPTIONAL_DEEP_MAP = {
    "Lamp": "lamp",
}
DEEP_CATEGORIES = ("vacuum_cleaner", "power_tool", "small_kitchen_appliance")
OPTIONAL_CATEGORIES = ("lamp",)


def map_category(product_category: str) -> tuple[str, str]:
    """Return (fixfirst_category, tier) for an ORA product_category."""
    pc = (product_category or "").strip()
    if pc in DEEP_CATEGORY_MAP:
        return DEEP_CATEGORY_MAP[pc], "deep"
    if pc in OPTIONAL_DEEP_MAP:
        return OPTIONAL_DEEP_MAP[pc], "optional"
    return "generic", "generic"


# --- cleaning thresholds ---
MIN_PROBLEM_LEN = 15          # drop problem text shorter than this (post-scrub)
GATE1_MIN_PER_CATEGORY = 1000  # Gate 1 item 2: ≥3 deep categories with ≥ this many usable rows

# --- splits ---
TEST_FRAC = 0.15
VAL_FRAC = 0.15
SEED = 20261220
# Temporal split: events on/after this date are the temporal test set.
TEMPORAL_TEST_FROM = "2025-07-01"

# --- PII scrubbing (applied before storing/displaying problem text) ---
EMAIL_RE = re.compile(r"[\w.\-+]+@[\w\-]+\.[\w.\-]+")
# Loose phone matcher: 9+ digits possibly with separators / country code.
PHONE_RE = re.compile(r"(?<!\w)(\+?\d[\d\s().\-]{8,}\d)(?!\w)")


def scrub_pii(text: str) -> str:
    text = EMAIL_RE.sub("[email]", text)
    text = PHONE_RE.sub("[phone]", text)
    return text


# --- S2: embedding model ---
# Small, CPU-friendly, Apache-2.0 sentence encoder. Pin the revision for repro;
# recorded in ATTRIBUTIONS.md.
EMB_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
EMB_MODEL_REVISION = "main"
EMB_DIM = 384
EMB_BATCH_SIZE = 64

# --- S2: retrieval defaults ---
RETRIEVE_K = 20            # default top-k similar cases

# --- S2: abstention thresholds (brief §9.4; exercised in eval) ---
# Abstain ("can't tell") when the evidence is too thin to trust a prediction.
ABSTAIN_MIN_SIMILAR = 20       # fewer than this many usable similar cases
ABSTAIN_MIN_SIMILARITY = 0.30  # best cosine similarity below this
ABSTAIN_MIN_TOP_PROB = 0.45    # calibrated top-class probability below this

# --- S2: outcome models ---
MODEL_IDS = ("m1_tfidf_lr", "m2_emb_lr", "m3_knn")

# --- leakage audit ---
# Phrases in the PROBLEM text that may describe the OUTCOME (label leakage).
# Measured per class; masking decision is made in S2 eval (brief §8.2).
LEAKAGE_PHRASES = [
    "replaced", "replacement", "fixed", "repaired", "repair", "new part",
    "beyond repair", "could not be repaired", "couldn't be repaired",
    "not repairable", "unrepairable", "end of life", "scrapped", "binned",
    "working now", "works now", "now working", "soldered", "resoldered",
    "spare part", "no spares", "not worth repairing", "recycled",
]
