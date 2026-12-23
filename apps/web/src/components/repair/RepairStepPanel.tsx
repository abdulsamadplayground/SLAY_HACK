import type { RepairStep } from "../../types/report.ts";

/**
 * The current curated step: instruction, precautions, and stop-conditions.
 * The instruction is curated library text (paraphrased by the agent, never
 * freely authored). When there is no active step a short lead-in is shown.
 */
export default function RepairStepPanel({
  step,
  lead,
}: {
  step: RepairStep | null;
  lead?: string;
}) {
  if (!step) {
    return (
      <div className="rounded-xl border border-line bg-white p-4 text-sm text-muted shadow-card">
        {lead ?? "Follow the assistant to begin the next step."}
      </div>
    );
  }
  return (
    <div className="rounded-xl border border-line bg-white p-4 shadow-card">
      <p className="text-sm font-medium text-ink">{step.instruction}</p>
      {step.preconditions.length > 0 && (
        <p className="mt-2 text-xs text-muted">
          First: {step.preconditions.join("; ")}
        </p>
      )}
      {step.stop_conditions.length > 0 && (
        <p className="mt-1 text-xs font-semibold text-verdict-danger">
          Stop if: {step.stop_conditions.join("; ")}
        </p>
      )}
    </div>
  );
}
