import type { AgentTurn, VerificationResult } from "../../types/report.ts";

/**
 * Shows the still frame the user captured with the live agent's *actual* read of
 * it overlaid on top — the visible proof that the vision model looked at this
 * exact image. It never fabricates a result: it renders whatever
 * `verification_status` / `message` the agent returned. In scripted/offline mode
 * the agent honestly reports it could not inspect the photo, and the overlay
 * says so (neutral "you confirm") rather than implying the AI verified anything.
 */

type Verdict = {
  label: string;
  icon: string;
  ring: string; // border/background accent
  chip: string; // chip text + bg
};

const VERDICT: Record<VerificationResult, Verdict> = {
  confirmed: {
    label: "AI confirmed — looks done",
    icon: "✓",
    ring: "border-verdict-safe",
    chip: "bg-verdict-safe text-white",
  },
  uncertain: {
    label: "AI unsure — show it again",
    icon: "?",
    ring: "border-verdict-check",
    chip: "bg-verdict-check text-white",
  },
  failed: {
    label: "AI couldn't confirm this",
    icon: "✕",
    ring: "border-verdict-danger",
    chip: "bg-verdict-danger text-white",
  },
  not_applicable: {
    label: "Offline — you confirm the result",
    icon: "📷",
    ring: "border-line",
    chip: "bg-ink/80 text-white",
  },
};

export default function VisionOverlay({
  frameUrl,
  turn,
  analyzing,
  live = false,
}: {
  frameUrl: string | null;
  turn: AgentTurn | null;
  analyzing: boolean;
  /** Whether the session runs the live vision agent — drives the badge before
   *  the turn returns, so it never flashes "Offline" mid-analysis. */
  live?: boolean;
}) {
  if (!frameUrl) return null;

  const verdict = turn ? VERDICT[turn.verification_status] : null;
  // Once the turn returns, trust its source; before that, the session's mode.
  const isLive = turn ? turn.source === "live" : live;

  return (
    <div
      className={`relative overflow-hidden rounded-xl border-2 bg-black ${
        verdict ? verdict.ring : "border-brand-300"
      }`}
      role="group"
      aria-label="Captured photo with the assistant's visual check"
    >
      {/* The exact frame the agent was shown */}
      <img
        src={frameUrl}
        alt="The photo you showed the assistant"
        className="h-56 w-full object-cover"
      />

      {/* Source badge — honest about whether a vision model actually looked */}
      <span
        className={`absolute left-2 top-2 flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
          isLive ? "bg-black/70 text-white" : "bg-white/85 text-ink"
        }`}
      >
        {isLive ? (
          <>
            <span className="h-2 w-2 animate-pulse rounded-full bg-red-500" />
            AI vision
          </>
        ) : (
          <>📷 Offline</>
        )}
      </span>

      {/* Analysing state — the model is looking at this frame right now */}
      {analyzing && (
        <div className="absolute inset-0 flex flex-col items-center justify-center bg-black/45 text-white">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-white/40 border-t-white" />
          <p className="mt-2 text-sm font-medium">Analysing the photo…</p>
        </div>
      )}

      {/* The agent's actual verdict on this frame */}
      {!analyzing && verdict && turn && (
        <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/85 to-transparent p-3 pt-8">
          <div className="flex items-center gap-2">
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-bold ${verdict.chip}`}
            >
              <span aria-hidden>{verdict.icon}</span> {verdict.label}
            </span>
            {turn.safety_flag && (
              <span className="inline-flex items-center rounded-full bg-verdict-danger px-2 py-0.5 text-[11px] font-bold text-white">
                ⚠️ hazard
              </span>
            )}
          </div>
          <p className="mt-1.5 text-sm text-white" aria-live="polite">
            {turn.message}
          </p>
        </div>
      )}
    </div>
  );
}
