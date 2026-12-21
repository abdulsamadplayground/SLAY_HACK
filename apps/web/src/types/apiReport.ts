// Mirrors the backend contract in services/api/fixfirst/schema.py
// (IntakeRequest + DiagnosisReport). Kept in a separate type from the UI's
// DiagnosisReport: the UI shape is adapted from this one (see lib/adaptReport.ts)
// so the presentational components stay stable if the API shifts.

import type { Outcome, Verdict, ReportMode } from "./report.ts";

/** POST /api/cases request body. Media extraction is S8; the caller may pass
 *  already-extracted photo/audio flags and OCR text (all untrusted). */
export interface IntakeRequest {
  category: string;
  text?: string;
  photo_flags?: string[];
  audio_flags?: string[];
  ocr_text?: string;
}

export interface ApiOutcomeEstimate {
  abstained: boolean;
  calibrated?: boolean;
  basis?: "model" | "similar_cases" | "none";
  sample_size?: number;
  probabilities?: Record<Outcome, number> | null;
  note?: string;
}

export interface ApiSimilarCase {
  case_id: string;
  snippet: string;
  category?: string;
  country?: string;
  year?: number | null;
  outcome?: Outcome | null;
  barrier?: string;
  similarity?: number;
}

export interface ApiCause {
  text: string;
  supporting_case_ids?: string[];
}

export interface ApiSafeStep {
  action_id: string;
  text: string;
  preconditions?: string[];
  stop_if?: string[];
}

export interface ApiProvenance {
  model_version?: string | null;
  index_version?: string | null;
  data_stamp?: string | null;
}

export interface ApiHelpResource {
  name: string;
  url: string;
  kind?: "community" | "guide" | "manufacturer";
  note?: string;
}

export interface ApiPhotoEvidence {
  label?: string;
  note?: string;
  unverified: true;
}

export interface ApiAudioEvidence {
  descriptor?: string;
  note?: string;
  unverified: true;
}

export interface ApiEvidence {
  text?: string;
  photos?: ApiPhotoEvidence[];
  audio?: ApiAudioEvidence | null;
}

export interface ApiDiagnosisReport {
  request_id: string;
  category: string;
  mode: ReportMode;
  verdict: Verdict;
  emergency?: boolean;
  headline: string;
  summary: string;
  outcome: ApiOutcomeEstimate;
  similar_cases?: ApiSimilarCase[];
  candidate_causes?: ApiCause[];
  safe_steps?: ApiSafeStep[];
  escalation?: string[];
  // Real API returns HelpResource objects; string tolerated for older payloads.
  help?: (ApiHelpResource | string)[];
  limitations?: string[];
  evidence?: ApiEvidence | null;
  safety_rule_ids?: string[];
  provenance?: ApiProvenance;
  disclaimer?: string;
}
