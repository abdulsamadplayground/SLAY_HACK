import type { OutcomeBlock, ReportStats } from "../../types/report.ts";
import { OUTCOME_ORDER, OUTCOME_LABEL } from "../../types/report.ts";
import { OUTCOME_BAR_CLASS, pct } from "../../lib/report.ts";
import Section from "./Section.tsx";

/**
 * Outcome odds, shown second, always WITH the sample size n (ui-guidelines §3).
 * When the model abstained, we show the abstain message instead of probabilities
 * — never a forced confident number.
 */
export default function OutcomeOdds({
  outcome,
  stats,
}: {
  outcome: OutcomeBlock;
  stats: ReportStats;
}) {
  const n = outcome.sample_size ?? stats.n;
  const sourceLabel =
    outcome.basis === "similar_cases"
      ? "Frequencies among similar real repairs"
      : outcome.calibrated
        ? "Calibrated estimate from similar real repairs"
        : "Estimate from similar real repairs";
  return (
    <Section
      title="Likely outcome"
      subtitle={`${sourceLabel} (sample size n = ${n.toLocaleString()}).`}
    >
      {outcome.abstained || !outcome.probabilities ? (
        <div className="rounded-lg border border-gray-300 bg-gray-50 p-3">
          <p className="text-sm font-semibold">Can&apos;t tell yet</p>
          <p className="mt-1 text-sm text-muted">
            {outcome.abstain_reason ??
              "Not enough closely matching cases to give calibrated odds."}
          </p>
        </div>
      ) : (
        <ul className="space-y-2">
          {OUTCOME_ORDER.map((o) => {
            const p = outcome.probabilities![o];
            const ci = outcome.ci95?.[o];
            const isPredicted = outcome.predicted === o;
            return (
              <li key={o}>
                <div className="mb-1 flex items-baseline justify-between text-sm">
                  <span className={isPredicted ? "font-semibold" : ""}>
                    {OUTCOME_LABEL[o]}
                    {isPredicted && (
                      <span className="ml-1 text-xs font-normal text-muted">
                        (most likely)
                      </span>
                    )}
                  </span>
                  <span className="tabular-nums font-semibold">{pct(p)}</span>
                </div>
                <div
                  className="h-3 w-full overflow-hidden rounded bg-gray-200"
                  role="img"
                  aria-label={`${OUTCOME_LABEL[o]}: ${pct(p)}${
                    ci ? `, 95% confidence ${pct(ci[0])} to ${pct(ci[1])}` : ""
                  }`}
                >
                  <div
                    className={`h-full ${OUTCOME_BAR_CLASS[o]}`}
                    style={{ width: `${Math.round(p * 100)}%` }}
                  />
                </div>
                {ci && (
                  <p className="mt-0.5 text-xs text-muted tabular-nums">
                    95% CI {pct(ci[0])}–{pct(ci[1])}
                  </p>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </Section>
  );
}
