import type { ReportStats } from "../../types/report.ts";
import { OUTCOME_ORDER, OUTCOME_LABEL } from "../../types/report.ts";
import { share, pct } from "../../lib/report.ts";
import OutcomeBarRow from "./OutcomeBarRow.tsx";
import OutcomeLegend from "./OutcomeLegend.tsx";

/**
 * Outcome distribution of the retrieved set, with counts AND n. Reads straight
 * from stats.outcome_counts so the rendered numbers equal the report JSON
 * exactly (S7 acceptance). Each row shows "count of n (share%)".
 */
export default function OutcomeBars({ stats }: { stats: ReportStats }) {
  const n = stats.n;
  return (
    <div>
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-sm font-semibold">
          How {n.toLocaleString()} similar repairs turned out
        </p>
        <OutcomeLegend />
      </div>
      <ul className="space-y-2.5">
        {OUTCOME_ORDER.map((o) => {
          const count = stats.outcome_counts[o] ?? 0;
          const frac = share(count, n);
          return (
            <OutcomeBarRow
              key={o}
              outcome={o}
              fraction={frac}
              value={
                <>
                  <span className="font-semibold text-ink">{count}</span> of {n}{" "}
                  ({pct(frac)})
                </>
              }
              tooltip={`${count} of ${n} · ${pct(frac)}`}
              ariaLabel={`${OUTCOME_LABEL[o]}: ${count} of ${n} cases, ${pct(frac)}`}
            />
          );
        })}
      </ul>
    </div>
  );
}
