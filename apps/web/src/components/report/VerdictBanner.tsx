import type { SafetyBlock } from "../../types/report.ts";
import { VERDICT_TOKENS } from "../../lib/report.ts";

/**
 * The verdict, shown first (ui-guidelines §3). Colour PLUS text PLUS icon.
 * For a DO_NOT_DIY fire/smoke/hazard case, the emergency message renders above
 * everything, in a distinct high-attention block.
 */
export default function VerdictBanner({ safety }: { safety: SafetyBlock }) {
  const t = VERDICT_TOKENS[safety.verdict];

  return (
    <div className="space-y-3">
      {safety.emergency && (
        <div
          role="alert"
          className="rounded-xl border-2 border-verdict-danger bg-verdict-danger-bg p-4 text-verdict-danger shadow-card"
        >
          <p className="flex items-start gap-2 text-sm font-semibold">
            <span aria-label="Emergency" role="img">
              🚨
            </span>
            <span>{safety.emergency}</span>
          </p>
        </div>
      )}

      <div
        className={`rounded-xl border-2 ${t.borderClass} ${t.bgClass} p-4 shadow-card`}
        role="status"
      >
        <div className="flex items-center gap-3">
          <span
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full border-2 ${t.borderClass} bg-white text-xl ${t.textClass}`}
            role="img"
            aria-label={t.iconLabel}
          >
            {t.icon}
          </span>
          <div>
            <p
              className={`text-lg font-extrabold uppercase tracking-wide ${t.textClass}`}
            >
              {t.label}
            </p>
            <p className="text-sm text-ink">{t.blurb}</p>
          </div>
        </div>
        {safety.reason && (
          <p className="mt-3 text-sm text-ink">{safety.reason}</p>
        )}
        {(safety.rule_id || safety.escalated) && (
          <p className="mt-2 text-xs text-muted">
            {safety.rule_id && <>Safety rule: {safety.rule_id}</>}
            {safety.escalated && (
              <> · escalated by the post-check (verdicts only ever rise)</>
            )}
          </p>
        )}
      </div>
    </div>
  );
}
