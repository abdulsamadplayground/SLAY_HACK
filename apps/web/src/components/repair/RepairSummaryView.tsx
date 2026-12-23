import type { RepairSummary } from "../../types/report.ts";

/**
 * End-of-session summary. Records what was attempted/completed and the user's
 * own yes/no on whether the device works — shown separately from how many steps
 * the app marked complete and from any AI verification (spec §7, invariant #5).
 */
export default function RepairSummaryView({ summary }: { summary: RepairSummary }) {
  const outcome =
    summary.outcome_reported_by_user == null
      ? "Not reported"
      : summary.outcome_reported_by_user
        ? "You said it's working again"
        : "You said it's still not working";
  return (
    <section className="space-y-3 rounded-xl border border-line bg-white p-4 shadow-card">
      <h2 className="text-base font-bold">Session summary</h2>
      <dl className="grid grid-cols-2 gap-2 text-sm">
        <dt className="text-muted">Steps completed</dt>
        <dd className="text-right font-medium">
          {summary.steps_completed} / {summary.steps_total}
        </dd>
        <dt className="text-muted">Steps attempted</dt>
        <dd className="text-right font-medium">{summary.steps_attempted}</dd>
        <dt className="text-muted">Unresolved</dt>
        <dd className="text-right font-medium">{summary.steps_unresolved}</dd>
        <dt className="text-muted">Finished as</dt>
        <dd className="text-right font-medium capitalize">
          {summary.completion_status || summary.status.toLowerCase()}
        </dd>
        <dt className="text-muted">Your result</dt>
        <dd className="text-right font-medium">{outcome}</dd>
      </dl>
      <p className="text-xs text-muted">
        “Steps completed” counts what you confirmed you did. It isn't a
        certification that the repair is safe or finished — if in doubt, ask a
        professional.
      </p>
    </section>
  );
}
