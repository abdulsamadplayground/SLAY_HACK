import type { NextStep, Verdict } from "../../types/report.ts";
import Section from "./Section.tsx";

/**
 * Safe next steps from the curated action library. Never rendered for a
 * DO_NOT_DIY verdict — hard stops get escalation text only, no steps, no
 * action_ids (safety.md §5). The caller already suppresses steps for
 * DO_NOT_DIY; this component double-guards.
 */
export default function NextSteps({
  steps,
  verdict,
}: {
  steps?: NextStep[];
  verdict: Verdict;
}) {
  if (verdict === "DO_NOT_DIY") return null;
  if (!steps || steps.length === 0) return null;

  return (
    <Section
      title="Safe next steps"
      subtitle="Only curated checks that are safe with the device unplugged."
    >
      <ol className="space-y-3">
        {steps.map((s, i) => (
          <li
            key={s.action_id}
            className="rounded-xl border border-line bg-white p-4 shadow-card"
          >
            <div className="flex items-start gap-3">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-brand-700 text-sm font-bold text-white">
                {i + 1}
              </span>
              <div className="min-w-0">
                <p className="text-sm font-medium text-ink">{s.text}</p>
                {s.preconditions && s.preconditions.length > 0 && (
                  <p className="mt-1 text-xs text-muted">
                    First: {s.preconditions.join("; ")}
                  </p>
                )}
                {s.stop_if && s.stop_if.length > 0 && (
                  <p className="mt-1 text-xs font-medium text-verdict-danger">
                    Stop if: {s.stop_if.join("; ")}
                  </p>
                )}
              </div>
            </div>
          </li>
        ))}
      </ol>
    </Section>
  );
}
