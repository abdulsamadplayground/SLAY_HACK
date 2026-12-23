import { useState } from "react";
import { ApiError, createRepairSession } from "../../lib/api.ts";
import { entryGate } from "../../lib/repair.ts";
import type { DiagnosisReport, RepairSession } from "../../types/report.ts";
import Button from "../ui/Button.tsx";
import RepairSessionScreen from "./RepairSessionScreen.tsx";

/**
 * "Start Guided Repair" entry, gated by the verdict (spec §5):
 * - SAFE_TO_TRY → enabled (full plan).
 * - CHECK_FIRST → enabled, restricted to preliminary checks (labelled so).
 * - DO_NOT_DIY → disabled, with the reason and professional-help pointer.
 *
 * Eligibility is also re-checked server-side; a refused start (403) is surfaced
 * here rather than silently swallowed.
 */
export default function GuidedRepairEntry({
  report,
  apiReport,
}: {
  report: DiagnosisReport;
  /** The raw backend report payload, sent so the server builds the plan from
   *  the exact approved actions it already computed. */
  apiReport?: unknown;
}) {
  const gate = entryGate(report.safety.verdict);
  const [session, setSession] = useState<RepairSession | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (session) {
    return (
      <RepairSessionScreen
        initialSession={session}
        onExit={() => {
          setSession(null);
          setError(null);
        }}
      />
    );
  }

  async function start() {
    setBusy(true);
    setError(null);
    try {
      const s = await createRepairSession({
        report: apiReport ?? toMinimalReport(report),
      });
      setSession(s);
    } catch (e) {
      setError(
        e instanceof ApiError
          ? e.status === 403
            ? "Guided repair isn't available for this diagnosis — please use the professional help options."
            : e.message
          : "Couldn't start the guided session. Is the service running?",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-3 rounded-xl border border-brand-200 bg-brand-50/40 p-4">
      <div>
        <h2 className="text-base font-bold">Guided repair</h2>
        <p className="mt-1 text-sm text-muted">{gate.reason}</p>
      </div>
      {gate.enabled ? (
        <Button onClick={start} loading={busy} loadingText="Starting…" block>
          {gate.label}
        </Button>
      ) : (
        <p className="rounded-lg border border-verdict-danger/40 bg-verdict-danger-bg px-3 py-2 text-sm text-verdict-danger">
          {gate.label}. See the professional help options below.
        </p>
      )}
      {error && (
        <p role="alert" className="text-sm text-verdict-danger">
          {error}
        </p>
      )}
    </section>
  );
}

/** Build a minimal backend-shaped report when only the adapted UI report is to
 *  hand (e.g. from a fixture). The server reads verdict + safe_steps ids. */
function toMinimalReport(report: DiagnosisReport): Record<string, unknown> {
  return {
    request_id: report.meta?.request_id ?? "ui",
    category: report.category,
    mode: report.mode,
    verdict: report.safety.verdict,
    headline: report.headline ?? "",
    summary: report.summary ?? "",
    outcome: { abstained: true },
    safe_steps: (report.next_steps ?? []).map((s) => ({
      action_id: s.action_id,
      text: s.text,
      preconditions: s.preconditions ?? [],
      stop_if: s.stop_if ?? [],
    })),
  };
}
