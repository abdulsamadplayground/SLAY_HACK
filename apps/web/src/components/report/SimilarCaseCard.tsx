import { forwardRef } from "react";
import type { SimilarCase } from "../../types/report.ts";
import { OUTCOME_TOKENS, pct } from "../../lib/report.ts";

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
      className={`rounded-xl border bg-white p-4 shadow-card transition-shadow ${
        highlighted
          ? "border-brand-500 ring-2 ring-brand-500"
          : "border-line"
      }`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="font-mono text-xs text-muted">{c.case_id}</span>
        {c.outcome && (
          <span className="inline-flex items-center gap-1 text-xs">
            <span
              className={`inline-block h-2 w-2 rounded-full ${OUTCOME_TOKENS[c.outcome].fillClass}`}
              aria-hidden="true"
            />
            <span aria-hidden="true" className={OUTCOME_TOKENS[c.outcome].textClass}>
              {OUTCOME_TOKENS[c.outcome].icon}
            </span>
            {OUTCOME_TOKENS[c.outcome].label}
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
