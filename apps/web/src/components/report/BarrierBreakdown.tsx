import type { ReportStats } from "../../types/report.ts";
import { sum, share, pct } from "../../lib/report.ts";

/**
 * Why the end-of-life cases ended, from stats.barrier_counts. Degrades to
 * nothing when there are no end-of-life barriers in the data.
 */
export default function BarrierBreakdown({ stats }: { stats: ReportStats }) {
  const barriers = stats.barrier_counts;
  if (!barriers || Object.keys(barriers).length === 0) return null;

  const total = sum(barriers);
  const rows = Object.entries(barriers).sort((a, b) => b[1] - a[1]);

  return (
    <div>
      <p className="mb-2 text-sm font-semibold">
        When these were beyond repair, why ({total} end-of-life cases)
      </p>
      <ul className="space-y-2">
        {rows.map(([label, count]) => {
          const frac = share(count, total);
          return (
            <li key={label}>
              <div className="mb-1 flex items-baseline justify-between gap-2 text-sm">
                <span>{label}</span>
                <span className="tabular-nums whitespace-nowrap text-muted">
                  <span className="font-semibold text-ink">{count}</span> (
                  {pct(frac)})
                </span>
              </div>
              <div
                className="h-2.5 w-full overflow-hidden rounded-full bg-gray-100"
                role="img"
                aria-label={`${label}: ${count} of ${total}, ${pct(frac)}`}
              >
                <div
                  className="h-full min-w-[0.25rem] rounded-full bg-gray-400"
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
