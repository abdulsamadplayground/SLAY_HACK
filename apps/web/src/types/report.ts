// FixFirst diagnosis-report types.
//
// This mirrors the report shape documented in docs/DEVELOPMENT_PLAN.md (§3, §12)
// and docs/steering/ui-guidelines.md. The authoritative schema is the backend's
// Pydantic model (services/api/schema.py, owned by another worker and defined
// concurrently). Until the API is wired, the UI runs standalone from the
// labelled fixtures in src/fixtures/. Fields are intentionally permissive so the
// UI can degrade gracefully when the backend omits them (template mode, no
// photo/audio, abstain).

export type Verdict = "SAFE_TO_TRY" | "CHECK_FIRST" | "DO_NOT_DIY";
export type Outcome = "fixed" | "repairable" | "end_of_life";
export type ReportMode = "llm" | "template" | "demo";
export type DeviceCategory =
  | "vacuum_cleaner"
  | "power_tool"
  | "small_kitchen_appliance";

export interface SafetyBlock {
  verdict: Verdict;
  /** id of the deterministic rule that set this verdict (safety.md §7). */
  rule_id?: string;
  /** Plain-language reason shown to the user (optional; the verdict blurb
   *  already explains the verdict generically). */
  reason?: string;
  /** Shown first, before anything else, for fire/smoke/burning cases. */
  emergency?: string;
  /** True when the post-LLM gate raised the verdict (monotonic). */
  escalated?: boolean;
}

export interface OutcomeBlock {
  /** When true, the model declined to predict; probabilities are omitted. */
  abstained: boolean;
  /** Calibrated probabilities over the three outcomes (sum ~= 1). */
  probabilities?: Record<Outcome, number>;
  /** Optional 95% CI per outcome, [low, high]. */
  ci95?: Partial<Record<Outcome, [number, number]>>;
  predicted?: Outcome;
  /** Why the model abstained, when abstained is true. */
  abstain_reason?: string;
  /** Authoritative sample size behind the odds (may exceed the shown cases). */
  sample_size?: number;
  /** True when the probabilities come from a calibrated model. */
  calibrated?: boolean;
  /** Where the odds come from: a model, similar-case frequencies, or none. */
  basis?: "model" | "similar_cases" | "none";
}

/**
 * The single source of truth for every number in the Evidence Explorer.
 * Aggregates are computed in backend code over the full retrieved set (size n).
 */
export interface ReportStats {
  /** Sample size: how many real cases the aggregates summarise. */
  n: number;
  /** Count of retrieved cases by outcome (sums to n). */
  outcome_counts: Record<Outcome, number>;
  /** For end-of-life cases only: why they ended (sums to outcome_counts.end_of_life). */
  barrier_counts?: Record<string, number>;
  /** Retrieved-set distribution by country (ISO3) for the filter. */
  by_country?: Record<string, number>;
  /** Retrieved-set distribution by year for the filter. */
  by_year?: Record<string, number>;
}

export interface SimilarCase {
  case_id: string;
  /** Anonymised problem snippet from the ORA record. */
  snippet: string;
  category?: DeviceCategory | string;
  /** Optional — the API may omit country/year/outcome on a case. */
  country?: string;
  year?: number;
  outcome?: Outcome;
  /** Cosine similarity to the query, 0..1. */
  similarity: number;
  /** Present on end-of-life cases. */
  barrier?: string;
}

export interface Cause {
  id: string;
  title: string;
  description: string;
  /** case_ids that must exist in similar_cases (validated server-side). */
  supporting_case_ids: string[];
}

export interface NextStep {
  /** id from the curated safe-action library; never present when DO_NOT_DIY. */
  action_id: string;
  text: string;
  preconditions?: string[];
  stop_if?: string[];
}

export interface HelpLink {
  name: string;
  /** Optional — the API returns help as plain text; a row without a url is
   *  rendered as text rather than a link. */
  url?: string;
  kind?: "repair_cafe" | "listing" | "guide";
}

/** A single repair place returned by GET /api/nearby (OpenStreetMap data). */
export interface NearbyShop {
  name: string;
  kind?: string;
  distance_km: number;
  address?: string;
  osm_url: string;
  lat: number;
  lon: number;
}

/** Result of the live "repair shops near me" lookup. Additive — the core report
 *  never depends on it; a non-"ok" status degrades to the static help links. */
export interface NearbyResult {
  postcode: string;
  category: string;
  shops: NearbyShop[];
  source: "openstreetmap";
  attribution: string;
  status: "ok" | "no_results" | "geocode_failed" | "lookup_failed";
  note?: string;
}

export interface PhotoFinding {
  label: string;
  note: string;
  /** Always true — photo findings are machine guesses, never verified. */
  unverified: true;
}

export interface AudioFinding {
  descriptor: string;
  note?: string;
  unverified: true;
}

export interface EvidenceBlock {
  text?: string;
  photos?: PhotoFinding[];
  audio?: AudioFinding;
}

export interface DiagnosisReport {
  /** Marks fixture/sample data so the UI can label it; absent on real reports. */
  is_fixture?: boolean;
  mode: ReportMode;
  category: DeviceCategory | string;
  category_label: string;
  /** Short prose headline (from the LLM or template). */
  headline?: string;
  /** Longer prose explanation (from the LLM or template). */
  summary?: string;
  /** Guidance-not-inspection disclaimer from the API. */
  disclaimer?: string;
  safety: SafetyBlock;
  outcome: OutcomeBlock;
  stats: ReportStats;
  causes: Cause[];
  similar_cases: SimilarCase[];
  /** Suppressed (empty/absent) when verdict is DO_NOT_DIY. */
  next_steps?: NextStep[];
  help?: HelpLink[];
  limitations: string[];
  evidence?: EvidenceBlock;
  meta?: {
    request_id?: string;
    generated_at?: string;
    dataset_version?: string;
  };
}

export const OUTCOME_ORDER: Outcome[] = ["fixed", "repairable", "end_of_life"];

export const OUTCOME_LABEL: Record<Outcome, string> = {
  fixed: "Fixed",
  repairable: "Repairable",
  end_of_life: "End of life",
};
