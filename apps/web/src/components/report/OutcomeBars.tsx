import type { ReportStats } from "../../types/report.ts";
import { OUTCOME_ORDER, OUTCOME_LABEL } from "../../types/report.ts";
import { OUTCOME_BAR_CLASS, share, pct } from "../../lib/report.ts";

/**
 * Outcome distribution of the retrieved set, with counts AND n. Reads straight
 * from stats.outcome_counts so the rendered numbers equal the report JSON
 * exactly (S7 acceptance). Each row shows "count of n (share%)".
 */
export default function OutcomeBars({ stats }: { stats: ReportStats }) {
  const n = stats.n;
  return (
    <div>
      <p className="mb-2 text-sm font-semibold">
        How {n.toLocaleString()} similar repairs turned out
      </p>
      <ul className="space-y-2">
        {OUTCOME_ORDER.map((o) => {
          const count = stats.outcome_counts[o] ?? 0;
          const frac = share(count, n);
          return (
            <li key={o}>
              <div className="mb-1 flex items-baseline justify-between text-sm">
                <span>{OUTCOME_LABEL[o]}</span>
                <span className="tabular-nums text-muted">
                  <span className="font-semibold text-ink">{count}</span> of {n}{" "}
                  ({pct(frac)})
                </span>
              </div>
              <div
                className="h-3 w-full overflow-hidden rounded bg-gray-200"
                role="img"
                aria-label={`${OUTCOME_LABEL[o]}: ${count} of ${n} cases, ${pct(frac)}`}
              >
                <div
                  className={`h-full ${OUTCOME_BAR_CLASS[o]}`}
                  style={{ width: `${Math.round(frac * 100)}%` }}
                />
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
