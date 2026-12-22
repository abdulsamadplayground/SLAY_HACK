"""Pydantic models: the intake request, the LLM's constrained draft, and the
diagnosis report (brief §9.5, §11).

Design rule: **numbers are injected by code, never by the LLM.** The LLM only
fills :class:`LLMDraft` (prose + references to existing case_ids / action_ids).
All numeric fields (probabilities, sample sizes, similarities, counts) live on
the report and are set by the pipeline from retrieval/prediction output.
"""

from __future__ import annotations

from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

Category = str  # validated against the safe-action library at runtime
Outcome = Literal["fixed", "repairable", "end_of_life"]
VerdictStr = Literal["SAFE_TO_TRY", "CHECK_FIRST", "DO_NOT_DIY"]
Mode = Literal["llm", "template", "demo"]


# --- intake ------------------------------------------------------------------
class IntakeRequest(BaseModel):
    """What the client sends. Media upload/extraction is S8; here the caller may
    pass already-extracted photo/audio flags and OCR text. All text is untrusted."""

    category: Category
    text: str = Field(default="", max_length=4000)
    photo_flags: list[str] = Field(default_factory=list)
    audio_flags: list[str] = Field(default_factory=list)
    ocr_text: str = Field(default="", max_length=4000)


# --- the ONLY thing the LLM is allowed to produce ----------------------------
class LLMCause(BaseModel):
    # Accept the field under "text" (our canonical name) or "description" — some
    # OpenAI-compatible models name it the latter. populate_by_name keeps our own
    # code/tests constructing with text= working.
    model_config = ConfigDict(populate_by_name=True)

    text: str = Field(max_length=400, validation_alias=AliasChoices("text", "description"))
    supporting_case_ids: list[str] = Field(default_factory=list)


class LLMDraft(BaseModel):
    """Constrained LLM output. No numeric fields — the LLM cannot emit numbers.

    Validated against the retrieved case ids and the safe-action library before
    use (see :mod:`fixfirst.explain.validators`)."""

    headline: str = Field(max_length=200)
    summary: str = Field(max_length=1200)
    causes: list[LLMCause] = Field(default_factory=list)
    recommended_action_ids: list[str] = Field(default_factory=list)


# --- report sub-models (numbers set by code) ---------------------------------
class OutcomeEstimate(BaseModel):
    abstained: bool
    calibrated: bool = False
    basis: Literal["model", "similar_cases", "none"] = "none"
    sample_size: int = 0
    probabilities: dict[Outcome, float] | None = None
    note: str = ""


class SimilarCase(BaseModel):
    case_id: str
    snippet: str
    category: str = ""
    country: str = ""
    year: int | None = None
    outcome: Outcome | None = None
    barrier: str = ""
    similarity: float = 0.0


class Cause(BaseModel):
    text: str
    supporting_case_ids: list[str] = Field(default_factory=list)


class SafeStep(BaseModel):
    action_id: str
    text: str
    preconditions: list[str] = Field(default_factory=list)
    stop_if: list[str] = Field(default_factory=list)


class Provenance(BaseModel):
    model_version: str | None = None
    index_version: str | None = None
    data_stamp: str | None = None


class HelpResource(BaseModel):
    """A real-world help link (community repair, guide, or manufacturer)."""

    name: str
    url: str
    kind: Literal["community", "guide", "manufacturer"] = "community"
    note: str = ""


# --- live "repair shops near me" lookup (additive; NOT part of the pipeline) --
# Powered by OpenStreetMap via the separate GET /api/nearby endpoint. The core
# diagnosis never depends on these — they degrade to the static HelpResource
# links above when the network or OSM is unavailable.
class NearbyShop(BaseModel):
    """A single repair place from OpenStreetMap (via Overpass)."""

    name: str
    kind: str = ""  # human-readable tag label, e.g. "Electronics repair"
    distance_km: float
    address: str = ""
    osm_url: str
    lat: float
    lon: float


class NearbyResult(BaseModel):
    """Result of a GET /api/nearby lookup. Always valid, never raised past the
    endpoint: a failure returns an empty ``shops`` list with a non-"ok" status."""

    postcode: str  # echo of the query (as received)
    category: str  # echo of the query
    shops: list[NearbyShop] = Field(default_factory=list)
    source: Literal["openstreetmap"] = "openstreetmap"
    attribution: str = (
        "Shop data © OpenStreetMap contributors, licensed under the ODbL "
        "(openstreetmap.org/copyright). Geocoding via Nominatim."
    )
    status: Literal["ok", "no_results", "geocode_failed", "lookup_failed"] = "ok"
    note: str = ""


# --- evidence (what the user supplied; findings are unverified) ---------------
class PhotoEvidence(BaseModel):
    label: str = "photo"
    note: str = ""
    unverified: Literal[True] = True


class AudioEvidence(BaseModel):
    descriptor: str = ""
    note: str = ""
    unverified: Literal[True] = True


class Evidence(BaseModel):
    text: str = ""
    photos: list[PhotoEvidence] = Field(default_factory=list)
    audio: AudioEvidence | None = None


class DiagnosisReport(BaseModel):
    """The full report returned to the client and persisted."""

    request_id: str
    category: Category
    mode: Mode
    verdict: VerdictStr
    emergency: bool = False

    headline: str
    summary: str

    outcome: OutcomeEstimate
    similar_cases: list[SimilarCase] = Field(default_factory=list)
    candidate_causes: list[Cause] = Field(default_factory=list)

    # Empty for DO_NOT_DIY (hard stops carry escalation only, no action_id).
    safe_steps: list[SafeStep] = Field(default_factory=list)
    escalation: list[str] = Field(default_factory=list)

    help: list[HelpResource] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    evidence: Evidence | None = None

    safety_rule_ids: list[str] = Field(default_factory=list)
    provenance: Provenance = Field(default_factory=Provenance)
    disclaimer: str = (
        "FixFirst offers guidance based on real repair records, not a certified "
        "inspection. If in doubt, consult a qualified professional."
    )
