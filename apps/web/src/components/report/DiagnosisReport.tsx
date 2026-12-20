import { useState } from "react";
import type { DiagnosisReport as Report } from "../../types/report.ts";
import VerdictBanner from "./VerdictBanner.tsx";
import OutcomeOdds from "./OutcomeOdds.tsx";
import CausesList from "./CausesList.tsx";
import EvidenceExplorer from "./EvidenceExplorer.tsx";
import NextSteps from "./NextSteps.tsx";
import HelpSection from "./HelpSection.tsx";
import Limitations from "./Limitations.tsx";

const MODE_LABEL: Record<Report["mode"], string> = {
  llm: "LLM explanation",
  template: "Template mode (no LLM)",
  demo: "Demo mode",
};

/**
 * Renders a full diagnosis report in the required order (ui-guidelines §3):
 * verdict → outcome odds (with n) → causes (cited) → Evidence Explorer →
 * safe next steps → help → limitations → attribution.
 *
 * DO_NOT_DIY suppresses the steps section (enforced here and in NextSteps).
 */
export default function DiagnosisReport({ report }: { report: Report }) {
  const [highlightedCaseId, setHighlightedCaseId] = useState<string | null>(
    null,
  );
  const isHardStop = report.safety.verdict === "DO_NOT_DIY";

  return (
    <div className="space-y-6">
      {/* Fixture / mode banner — mock data is always labelled. */}
      <div className="flex flex-wrap items-center gap-2 text-xs">
        {report.is_fixture && (
          <span className="rounded bg-amber-100 px-2 py-0.5 font-semibold text-verdict-check">
            Sample data (fixture) — numbers are illustrative, not measured
          </span>
        )}
        <span className="rounded bg-gray-100 px-2 py-0.5 text-muted">
          {report.category_label} · {MODE_LABEL[report.mode]}
        </span>
      </div>

      <VerdictBanner safety={report.safety} />

      <OutcomeOdds outcome={report.outcome} stats={report.stats} />

      <CausesList causes={report.causes} onCiteClick={setHighlightedCaseId} />

      <EvidenceExplorer report={report} highlightedCaseId={highlightedCaseId} />

      {!isHardStop && (
        <NextSteps steps={report.next_steps} verdict={report.safety.verdict} />
      )}

      <HelpSection help={report.help} />

      <Limitations items={report.limitations} />

      <section className="border-t border-gray-200 pt-3 text-xs text-muted">
        <p>
          Repair cases from the{" "}
          <a
            href="https://openrepair.org/open-data/"
            target="_blank"
            rel="noopener noreferrer"
          >
            Open Repair Alliance
          </a>{" "}
          (CC BY-SA 4.0){report.meta?.dataset_version && <>, {report.meta.dataset_version}</>}.
          Shown anonymised.
        </p>
      </section>
    </div>
  );
}
