import type { Verdict } from "../../types/report.ts";

const VERDICT_TEXT: Record<Verdict, { label: string; blurb: string; tone: string }> = {
  SAFE_TO_TRY: {
    label: "Safe to try",
    blurb: "Curated checks, device unplugged.",
    tone: "border-verdict-safe bg-verdict-safe-bg text-verdict-safe",
  },
  CHECK_FIRST: {
    label: "Check first",
    blurb: "Preliminary checks only.",
    tone: "border-verdict-warn bg-verdict-warn-bg text-verdict-warn",
  },
  DO_NOT_DIY: {
    label: "Do not DIY",
    blurb: "Hard stop — professional help only.",
    tone: "border-verdict-danger bg-verdict-danger-bg text-verdict-danger",
  },
};

/**
 * Always-visible safety banner for a repair session. The verdict is a snapshot
 * of the deterministic S4 gate and never changes except to escalate — this
 * component only reflects it, it never decides it.
 */
export default function SafetyStatusIndicator({
  verdict,
  mode,
  safetyFlag = false,
}: {
  verdict: Verdict;
  mode?: "scripted" | "live";
  safetyFlag?: boolean;
}) {
  const v = VERDICT_TEXT[verdict];
  return (
    <div
      role="status"
      className={`flex flex-wrap items-center gap-2 rounded-xl border px-3 py-2 text-xs font-medium ${v.tone}`}
    >
      <span aria-hidden="true">🛡️</span>
      <span className="font-bold">{v.label}</span>
      <span className="opacity-80">{v.blurb}</span>
      {mode && (
        <span className="ml-auto rounded-full bg-white/60 px-2 py-0.5 text-[11px] uppercase tracking-wide">
          {mode === "live" ? "Live assistant" : "Offline guide"}
        </span>
      )}
      {safetyFlag && (
        <span className="w-full text-[11px] font-semibold">
          ⚠️ The assistant flagged a possible hazard — stop and consider expert help.
        </span>
      )}
    </div>
  );
}
