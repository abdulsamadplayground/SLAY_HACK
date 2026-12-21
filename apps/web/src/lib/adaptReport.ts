import type {
  DiagnosisReport,
  ReportStats,
  Outcome,
  Cause,
  SimilarCase,
  HelpLink,
  SafetyBlock,
  EvidenceBlock,
} from "../types/report.ts";
import { OUTCOME_ORDER } from "../types/report.ts";
import type { ApiDiagnosisReport, ApiSimilarCase } from "../types/apiReport.ts";

const CATEGORY_LABELS: Record<string, string> = {
  vacuum_cleaner: "Vacuum cleaner",
  power_tool: "Power tool",
  small_kitchen_appliance: "Small kitchen appliance",
};

function categoryLabel(category: string): string {
  return (
    CATEGORY_LABELS[category] ??
    category.replace(/_/g, " ").replace(/\b\w/g, (m) => m.toUpperCase())
  );
}

/**
 * Derive the Evidence Explorer aggregates from the retrieved cases. The API
 * returns no stats object, so the bars describe the cases it did return: counts
 * are over cases with a known outcome, so sum(outcome_counts) === n exactly
 * (keeps the "numbers match the data shown" invariant the Explorer relies on).
 */
function deriveStats(cases: ApiSimilarCase[]): ReportStats {
  const outcome_counts: Record<Outcome, number> = {
    fixed: 0,
    repairable: 0,
    end_of_life: 0,
  };
  const barrier_counts: Record<string, number> = {};
  const by_country: Record<string, number> = {};
  const by_year: Record<string, number> = {};
  let n = 0;

  for (const c of cases) {
    if (c.outcome && OUTCOME_ORDER.includes(c.outcome)) {
      outcome_counts[c.outcome] += 1;
      n += 1;
      if (c.outcome === "end_of_life" && c.barrier) {
        barrier_counts[c.barrier] = (barrier_counts[c.barrier] ?? 0) + 1;
      }
    }
    if (c.country) by_country[c.country] = (by_country[c.country] ?? 0) + 1;
    if (c.year != null)
      by_year[String(c.year)] = (by_year[String(c.year)] ?? 0) + 1;
  }

  return {
    // n is the number of classified example cases behind the bars; the odds
    // carry their own (possibly larger) sample_size on the outcome block.
    n,
    outcome_counts,
    barrier_counts:
      Object.keys(barrier_counts).length > 0 ? barrier_counts : undefined,
    by_country: Object.keys(by_country).length > 0 ? by_country : undefined,
    by_year: Object.keys(by_year).length > 0 ? by_year : undefined,
  };
}

function argmax(
  probs: Record<Outcome, number> | null | undefined,
): Outcome | undefined {
  if (!probs) return undefined;
  let best: Outcome | undefined;
  let bestP = -Infinity;
  for (const o of OUTCOME_ORDER) {
    const p = probs[o] ?? 0;
    if (p > bestP) {
      bestP = p;
      best = o;
    }
  }
  return best;
}

function toSafety(api: ApiDiagnosisReport): SafetyBlock {
  const escalationText = (api.escalation ?? []).join(" ").trim();
  const verdict = api.verdict ?? "CHECK_FIRST";
  const isHardStop = verdict === "DO_NOT_DIY";
  return {
    verdict,
    rule_id: api.safety_rule_ids?.[0],
    // Emergency text lives in escalation[] on the API; surface it in the
    // emergency block when the gate flagged one.
    emergency: api.emergency && escalationText ? escalationText : undefined,
    // Avoid showing the same escalation text twice: only use it as the verdict
    // reason when it is not already shown as an emergency.
    reason:
      isHardStop && !api.emergency && escalationText
        ? escalationText
        : undefined,
  };
}

function toCauses(api: ApiDiagnosisReport): Cause[] {
  return (api.candidate_causes ?? [])
    .filter((c) => c && (c.text ?? "").trim().length > 0)
    .map((c, i) => ({
      id: `cause-${i}`,
      title: c.text,
      description: "",
      supporting_case_ids: c.supporting_case_ids ?? [],
    }));
}

function toSimilarCases(api: ApiDiagnosisReport): SimilarCase[] {
  return (api.similar_cases ?? []).map((c) => ({
    case_id: c.case_id,
    snippet: c.snippet,
    category: c.category,
    country: c.country || undefined,
    year: c.year ?? undefined,
    outcome: c.outcome ?? undefined,
    similarity: c.similarity ?? 0,
    barrier: c.barrier || undefined,
  }));
}

function toHelp(api: ApiDiagnosisReport): HelpLink[] {
  return (api.help ?? [])
    .map((h): HelpLink | null => {
      // Real API sends objects; tolerate a plain string (older shape) too.
      if (typeof h === "string") return h ? { name: h } : null;
      if (!h || !h.name) return null;
      return { name: h.note ? `${h.name} — ${h.note}` : h.name, url: h.url || undefined };
    })
    .filter((h): h is HelpLink => h !== null);
}

function toEvidence(api: ApiDiagnosisReport): EvidenceBlock | undefined {
  const ev = api.evidence;
  if (!ev) return undefined;
  const photos = (ev.photos ?? []).map((p) => ({
    label: p.label || "photo",
    note: p.note ?? "",
    unverified: true as const,
  }));
  const audio = ev.audio
    ? {
        descriptor: ev.audio.descriptor ?? "",
        note: ev.audio.note || undefined,
        unverified: true as const,
      }
    : undefined;
  if (photos.length === 0 && !audio) return undefined;
  return { text: ev.text, photos, audio };
}

/**
 * Map a backend DiagnosisReport into the UI's report shape. Tolerant by design:
 * every field is optional-guarded so a drifted or partial payload degrades to an
 * empty section rather than throwing (a 200 with a valid report must always
 * render). The real contract is services/api/fixfirst/schema.py.
 */
export function adaptReport(api: ApiDiagnosisReport): DiagnosisReport {
  const outcome = api.outcome ?? { abstained: true };
  const sampleSize = outcome.sample_size ?? 0;
  return {
    is_fixture: false,
    mode: api.mode ?? "template",
    category: api.category ?? "",
    category_label: categoryLabel(api.category ?? ""),
    headline: api.headline || undefined,
    summary: api.summary || undefined,
    disclaimer: api.disclaimer,
    safety: toSafety(api),
    outcome: {
      abstained: outcome.abstained ?? !outcome.probabilities,
      probabilities: outcome.probabilities ?? undefined,
      predicted: argmax(outcome.probabilities),
      abstain_reason: outcome.note,
      sample_size: sampleSize || undefined,
      calibrated: outcome.calibrated,
      basis: outcome.basis,
    },
    stats: deriveStats(api.similar_cases ?? []),
    causes: toCauses(api),
    similar_cases: toSimilarCases(api),
    next_steps: api.verdict === "DO_NOT_DIY" ? [] : (api.safe_steps ?? []),
    help: toHelp(api),
    limitations: api.limitations ?? [],
    evidence: toEvidence(api),
    meta: {
      request_id: api.request_id,
      dataset_version: api.provenance?.data_stamp ?? undefined,
    },
  };
}
