import { OUTCOME_ORDER } from "../../types/report.ts";
import { OUTCOME_TOKENS } from "../../lib/report.ts";

/** Legend for the three outcome classes: colour swatch + icon + label. */
export default function OutcomeLegend() {
  return (
    <ul className="flex flex-wrap gap-x-4 gap-y-1" aria-label="Outcome key">
      {OUTCOME_ORDER.map((o) => {
        const t = OUTCOME_TOKENS[o];
        return (
          <li key={o} className="flex items-center gap-1.5 text-xs text-muted">
            <span
              aria-hidden="true"
              className={`inline-block h-2.5 w-2.5 rounded-sm ${t.fillClass}`}
            />
            <span aria-hidden="true" className={t.textClass}>
              {t.icon}
            </span>
            <span>{t.label}</span>
          </li>
        );
      })}
    </ul>
  );
}
