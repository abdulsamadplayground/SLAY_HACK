import { useState } from "react";
import { useNavigate } from "react-router-dom";
import type { DiagnosisReport as Report } from "../../types/report.ts";
import { setPassportReport } from "../../lib/passportStore.ts";
import VerdictBanner from "./VerdictBanner.tsx";
import OutcomeOdds from "./OutcomeOdds.tsx";
import CausesList from "./CausesList.tsx";
import EvidenceExplorer from "./EvidenceExplorer.tsx";
import WhatWeNoticed from "./WhatWeNoticed.tsx";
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
 * verdict → diagnosis prose → outcome odds (with n) → causes (cited) →
 * Evidence Explorer → safe next steps → help → limitations → attribution.
 *
 * DO_NOT_DIY suppresses the steps section (enforced here and in NextSteps).
 * `showPassportLink` offers a printable passport (hidden in the passport view
 * itself to avoid recursion).
 */
export default function DiagnosisReport({
  report,
  showPassportLink = true,
}: {
  report: Report;
  showPassportLink?: boolean;
}) {
  const [highlightedCaseId, setHighlightedCaseId] = useState<string | null>(
    null,
  );
  const navigate = useNavigate();
  const isHardStop = report.safety.verdict === "DO_NOT_DIY";

  function openPassport() {
    setPassportReport(report);
    navigate("/passport");
  }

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
        {showPassportLink && (
          <button
            type="button"
            onClick={openPassport}
            className="tap-target ml-auto rounded border border-gray-300 px-2 py-1 font-medium text-ink hover:bg-gray-50 print:hidden"
          >
            Save / print ↗
          </button>
        )}
      </div>

      <VerdictBanner safety={report.safety} />

      {(report.headline || report.summary) && (
        <section className="space-y-1">
          {report.headline && (
            <h2 className="text-base font-bold">{report.headline}</h2>
          )}
          {report.summary && (
            <p className="text-sm text-ink">{report.summary}</p>
          )}
        </section>
      )}

      {report.evidence && <WhatWeNoticed evidence={report.evidence} />}

      <OutcomeOdds outcome={report.outcome} stats={report.stats} />

      <CausesList causes={report.causes} onCiteClick={setHighlightedCaseId} />

      <EvidenceExplorer report={report} highlightedCaseId={highlightedCaseId} />

      {!isHardStop && (
        <NextSteps steps={report.next_steps} verdict={report.safety.verdict} />
      )}

      <HelpSection help={report.help} />

      <Limitations items={report.limitations} />

      <section className="border-t border-gray-200 pt-3 text-xs text-muted">
        {report.disclaimer && <p className="mb-2">{report.disclaimer}</p>}
        <p>
          Repair cases from the{" "}
          <a
            href="https://openrepair.org/open-data/"
            target="_blank"
            rel="noopener noreferrer"
          >
            Open Repair Alliance
          </a>{" "}
          (CC BY-SA 4.0)
          {report.meta?.dataset_version && <>, {report.meta.dataset_version}</>}.
          Shown anonymised.
        </p>
      </section>
    </div>
  );
}
