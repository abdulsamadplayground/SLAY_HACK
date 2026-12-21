import type { OutcomeBlock, ReportStats } from "../../types/report.ts";
import { OUTCOME_ORDER, OUTCOME_LABEL } from "../../types/report.ts";
import { pct } from "../../lib/report.ts";
import Section from "./Section.tsx";
import OutcomeBarRow from "./OutcomeBarRow.tsx";
import OutcomeLegend from "./OutcomeLegend.tsx";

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
  const abstained = outcome.abstained || !outcome.probabilities;
  return (
    <Section
      title="Likely outcome"
      subtitle={`${sourceLabel} (sample size n = ${n.toLocaleString()}).`}
    >
      {abstained ? (
        <div className="rounded-xl border border-gray-200 bg-gray-50 p-4">
          <p className="flex items-center gap-2 text-sm font-semibold">
            <span aria-hidden="true" className="text-muted">
              ?
            </span>
            Can&apos;t tell yet
          </p>
          <p className="mt-1 text-sm text-muted">
            {outcome.abstain_reason ??
              "Not enough closely matching cases to give calibrated odds."}
          </p>
        </div>
      ) : (
        <>
          <div className="mb-2 flex justify-end">
            <OutcomeLegend />
          </div>
          <ul className="space-y-2.5">
            {OUTCOME_ORDER.map((o) => {
              const p = outcome.probabilities![o];
              const ci = outcome.ci95?.[o];
              const isPredicted = outcome.predicted === o;
              return (
                <OutcomeBarRow
                  key={o}
                  outcome={o}
                  fraction={p}
                  emphasized={isPredicted}
                  emphasisNote={isPredicted ? "(most likely)" : undefined}
                  value={<span className="font-semibold text-ink">{pct(p)}</span>}
                  tooltip={
                    ci
                      ? `${pct(p)} · 95% CI ${pct(ci[0])}–${pct(ci[1])}`
                      : pct(p)
                  }
                  ariaLabel={`${OUTCOME_LABEL[o]}: ${pct(p)}${
                    ci ? `, 95% confidence ${pct(ci[0])} to ${pct(ci[1])}` : ""
                  }`}
                  subline={
                    ci ? (
                      <>
                        95% CI {pct(ci[0])}–{pct(ci[1])}
                      </>
                    ) : undefined
                  }
                />
              );
            })}
          </ul>
        </>
      )}
    </Section>
  );
}
