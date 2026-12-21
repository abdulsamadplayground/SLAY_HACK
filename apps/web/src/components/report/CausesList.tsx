import type { Cause } from "../../types/report.ts";
import Section from "./Section.tsx";

/**
 * Candidate causes, third in the report order, each citing the real cases that
 * support it (ui-guidelines §3). The citations are case_ids the backend
 * validates against the retrieved set; here we show them as chips.
 */
export default function CausesList({
  causes,
  onCiteClick,
}: {
  causes: Cause[];
  onCiteClick?: (caseId: string) => void;
}) {
  if (causes.length === 0) return null;

  return (
    <Section
      title="What might be wrong"
      subtitle="Candidate causes, each citing similar real repairs."
    >
      <ol className="space-y-3">
        {causes.map((c) => (
          <li
            key={c.id}
            className="rounded-xl border border-line bg-white p-4 shadow-card"
          >
            <h3 className="font-semibold">{c.title}</h3>
            <p className="mt-1 text-sm text-muted">{c.description}</p>
            {c.supporting_case_ids.length > 0 && (
              <p className="mt-2 flex flex-wrap items-center gap-1 text-xs">
                <span className="text-muted">Based on:</span>
                {c.supporting_case_ids.map((id) =>
                  onCiteClick ? (
                    <button
                      key={id}
                      type="button"
                      onClick={() => onCiteClick(id)}
                      className="tap-target rounded-md border border-brand-200 bg-brand-50 px-2 py-0.5 font-mono text-xs text-brand-800 hover:bg-brand-100"
                    >
                      {id}
                    </button>
                  ) : (
                    <span
                      key={id}
                      className="rounded-md border border-line px-2 py-0.5 font-mono text-xs text-muted"
                    >
                      {id}
                    </span>
                  ),
                )}
              </p>
            )}
          </li>
        ))}
      </ol>
    </Section>
  );
}
