import type { ReactNode } from "react";
import type { Outcome } from "../../types/report.ts";
import { OUTCOME_TOKENS } from "../../lib/report.ts";

/**
 * One horizontal outcome bar: an icon + label, a right-aligned value, and a
 * fill in the outcome colour anchored to the baseline (left edge) with a
 * rounded data-end. The distinction never relies on colour alone — every row
 * carries the outcome icon + label, and a legend sits alongside the chart.
 *
 * A recessive track gridline sits behind the fill; hovering or focusing the bar
 * reveals a tooltip with the exact count + %. The `aria-label` conveys the same
 * numbers to assistive tech so the tooltip is pure enhancement.
 */
export default function OutcomeBarRow({
  outcome,
  fraction,
  value,
  tooltip,
  ariaLabel,
  emphasized = false,
  emphasisNote,
  subline,
}: {
  outcome: Outcome;
  /** 0..1 fill width. */
  fraction: number;
  /** Right-aligned value, e.g. "12 of 30 (40%)" or "40%". */
  value: ReactNode;
  /** Short count + % string shown in the hover/focus tooltip. */
  tooltip: string;
  ariaLabel: string;
  emphasized?: boolean;
  /** e.g. "(most likely)" shown next to the label. */
  emphasisNote?: string;
  /** Optional caption below the bar, e.g. a 95% CI. */
  subline?: ReactNode;
}) {
  const t = OUTCOME_TOKENS[outcome];
  const widthPct = Math.round(fraction * 100);
  return (
    <li>
      <div className="mb-1 flex items-baseline justify-between gap-2 text-sm">
        <span className={emphasized ? "font-semibold" : ""}>
          <span aria-hidden="true" className={`mr-1 ${t.textClass}`}>
            {t.icon}
          </span>
          {t.label}
          {emphasisNote && (
            <span className="ml-1 text-xs font-normal text-muted">
              {emphasisNote}
            </span>
          )}
        </span>
        <span className="tabular-nums text-muted">{value}</span>
      </div>
      <div
        className="group relative h-3 w-full overflow-visible rounded-full bg-gray-100"
        role="img"
        aria-label={ariaLabel}
        tabIndex={0}
        title={tooltip}
      >
        {/* Recessive gridline midpoint for scale. */}
        <span
          aria-hidden="true"
          className="pointer-events-none absolute inset-y-0 left-1/2 w-px bg-gray-200"
        />
        <div
          className={`h-full min-w-[0.25rem] rounded-full ${t.fillClass}`}
          style={{ width: `${widthPct}%` }}
        />
        {/* Tooltip: hover or keyboard focus. */}
        <span
          role="tooltip"
          className="pointer-events-none absolute -top-8 left-0 z-10 hidden whitespace-nowrap rounded-md bg-ink px-2 py-1 text-xs font-medium text-white shadow-lift group-hover:block group-focus-within:block"
        >
          {tooltip}
        </span>
      </div>
      {subline && (
        <p className="mt-0.5 text-xs tabular-nums text-muted">{subline}</p>
      )}
    </li>
  );
}
