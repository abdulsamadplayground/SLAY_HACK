import { forwardRef } from "react";
import type { SimilarCase } from "../../types/report.ts";
import { OUTCOME_LABEL } from "../../types/report.ts";
import { OUTCOME_BAR_CLASS, pct } from "../../lib/report.ts";

/**
 * One retrieved case, shown as evidence the user can read. Source-cited by
 * case_id and anonymised (snippet, country, year, outcome) with attribution to
 * the Open Repair Alliance data. `highlighted` is set when the user taps a
 * citation chip elsewhere in the report.
 */
const SimilarCaseCard = forwardRef<
  HTMLLIElement,
  { c: SimilarCase; highlighted?: boolean }
>(function SimilarCaseCard({ c, highlighted }, ref) {
  return (
    <li
      ref={ref}
      className={`rounded-lg border p-3 ${
        highlighted
          ? "border-verdict-safe ring-2 ring-verdict-safe"
          : "border-gray-200"
      }`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="font-mono text-xs text-muted">{c.case_id}</span>
        {c.outcome && (
          <span className="inline-flex items-center gap-1 text-xs">
            <span
              className={`inline-block h-2 w-2 rounded-full ${OUTCOME_BAR_CLASS[c.outcome]}`}
              aria-hidden="true"
            />
            {OUTCOME_LABEL[c.outcome]}
          </span>
        )}
      </div>
      <p className="mt-1 text-sm text-ink">{c.snippet}</p>
      {c.barrier && (
        <p className="mt-1 text-xs text-muted">Barrier: {c.barrier}</p>
      )}
      <p className="mt-2 text-xs text-muted">
        {[c.country, c.year, `similarity ${pct(c.similarity)}`]
          .filter(Boolean)
          .join(" · ")}
      </p>
    </li>
  );
});

export default SimilarCaseCard;
