import type { AgentTurn } from "../../types/report.ts";

const INTENT_LABEL: Record<AgentTurn["intent"], string> = {
  instruction: "Step",
  clarification: "Let's check",
  verification: "Checking your result",
  pause: "Paused",
  escalation: "Expert help",
  completion: "All done",
};

/** Scrollable list of agent turns (most recent last). Pure/presentational. */
export default function AgentTranscript({ turns }: { turns: AgentTurn[] }) {
  if (turns.length === 0) return null;
  return (
    <div className="space-y-2" aria-live="polite">
      {turns.map((t, i) => (
        <div
          key={i}
          className="rounded-xl border border-brand-100 bg-brand-50/60 p-3 text-sm text-ink"
        >
          <div className="mb-1 flex items-center gap-2 text-[11px] font-semibold uppercase tracking-wide text-brand-700">
            <span>{INTENT_LABEL[t.intent]}</span>
            <span className="rounded-full bg-white px-1.5 py-0.5 text-[10px] text-muted">
              {t.source === "live" ? "live" : "guide"}
            </span>
            {t.safety_flag && (
              <span className="text-verdict-danger">⚠️ hazard flagged</span>
            )}
          </div>
          <p>{t.message}</p>
        </div>
      ))}
    </div>
  );
}
