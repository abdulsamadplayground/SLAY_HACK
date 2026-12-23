import type { Progress } from "../../lib/repair.ts";

/** Step progress indicator (e.g. "Step 2 of 4"). Pure/presentational. */
export default function RepairProgress({ progress }: { progress: Progress }) {
  const { total, completed, current } = progress;
  const pct = total === 0 ? 0 : Math.round((completed / total) * 100);
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-xs font-medium text-muted">
        <span>
          {current != null
            ? `Step ${current} of ${total}`
            : `${completed} of ${total} steps done`}
        </span>
        <span>{pct}%</span>
      </div>
      <div
        className="h-2 w-full overflow-hidden rounded-full bg-brand-50"
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={total}
        aria-valuenow={completed}
      >
        <div
          className="h-full rounded-full bg-brand-700 transition-all"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
