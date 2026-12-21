import type { Verdict, Outcome, ReportStats } from "../types/report.ts";

/**
 * Verdict presentation tokens. Verdicts are always shown with colour PLUS text
 * PLUS icon — never colour alone (ui-guidelines §4). Classes reference the
 * `verdict.*` tokens defined in tailwind.config.js.
 */
export interface VerdictToken {
  label: string;
  /** Short accessible description of what the verdict means. */
  blurb: string;
  icon: string;
  /** Emoji/text icon has an aria-label so it is announced, not skipped. */
  iconLabel: string;
  textClass: string;
  bgClass: string;
  borderClass: string;
  dotClass: string;
}

export const VERDICT_TOKENS: Record<Verdict, VerdictToken> = {
  SAFE_TO_TRY: {
    label: "Safe to try",
    blurb: "These checks are safe to attempt yourself with the device unplugged.",
    icon: "✓",
    iconLabel: "Safe",
    textClass: "text-verdict-safe",
    bgClass: "bg-verdict-safe-bg",
    borderClass: "border-verdict-safe",
    dotClass: "bg-verdict-safe",
  },
  CHECK_FIRST: {
    label: "Check first",
    blurb: "Proceed with caution — only the unplugged checks below are advised.",
    icon: "!",
    iconLabel: "Caution",
    textClass: "text-verdict-check",
    bgClass: "bg-verdict-check-bg",
    borderClass: "border-verdict-check",
    dotClass: "bg-verdict-check",
  },
  DO_NOT_DIY: {
    label: "Do not DIY",
    blurb: "This looks unsafe to repair yourself. Please get professional help.",
    icon: "⛔",
    iconLabel: "Stop",
    textClass: "text-verdict-danger",
    bgClass: "bg-verdict-danger-bg",
    borderClass: "border-verdict-danger",
    dotClass: "bg-verdict-danger",
  },
};

/**
 * Outcome status presentation tokens for the odds + Evidence Explorer bars.
 * Each class is paired with an icon + text label so the distinction never
 * relies on colour alone (ui-guidelines §4); the palette is colourblind-safe.
 */
export interface OutcomeToken {
  label: string;
  icon: string;
  iconLabel: string;
  /** Solid fill colour for a bar. */
  fillClass: string;
  /** Soft tint for chips/legend swatches. */
  softBgClass: string;
  textClass: string;
}

export const OUTCOME_TOKENS: Record<Outcome, OutcomeToken> = {
  fixed: {
    label: "Fixed",
    icon: "✓",
    iconLabel: "Fixed",
    fillClass: "bg-outcome-fixed",
    softBgClass: "bg-outcome-fixed-bg",
    textClass: "text-outcome-fixed",
  },
  repairable: {
    label: "Repairable",
    icon: "🔧",
    iconLabel: "Repairable",
    fillClass: "bg-outcome-repairable",
    softBgClass: "bg-outcome-repairable-bg",
    textClass: "text-outcome-repairable",
  },
  end_of_life: {
    label: "End of life",
    icon: "✕",
    iconLabel: "End of life",
    fillClass: "bg-outcome-eol",
    softBgClass: "bg-outcome-eol-bg",
    textClass: "text-outcome-eol",
  },
};

/** @deprecated use OUTCOME_TOKENS[o].fillClass */
export const OUTCOME_BAR_CLASS: Record<Outcome, string> = {
  fixed: OUTCOME_TOKENS.fixed.fillClass,
  repairable: OUTCOME_TOKENS.repairable.fillClass,
  end_of_life: OUTCOME_TOKENS.end_of_life.fillClass,
};

/** Format a 0..1 probability as a whole-number percent string. */
export function pct(p: number): string {
  return `${Math.round(p * 100)}%`;
}

/** Share of a count within a total, as a 0..1 ratio (0 when total is 0). */
export function share(count: number, total: number): number {
  return total > 0 ? count / total : 0;
}

/** Sum of a count record's values. */
export function sum(counts: Record<string, number>): number {
  return Object.values(counts).reduce((a, b) => a + b, 0);
}

/**
 * The authoritative outcome distribution for the Evidence Explorer bars.
 * Reads directly from the report's stats object so the rendered numbers match
 * the report JSON exactly (ui-guidelines §5, S7 acceptance).
 */
export function outcomeDistribution(stats: ReportStats) {
  return {
    n: stats.n,
    counts: stats.outcome_counts,
  };
}
