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
import GuidedRepairEntry from "../repair/GuidedRepairEntry.tsx";
import ExplanationModeBadge from "./ExplanationModeBadge.tsx";
import Pill from "../ui/Pill.tsx";
import Button from "../ui/Button.tsx";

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
 * On desktop (`twoColumn`, the default) the verdict banner and outcome odds move
 * into a sticky left rail while the causes/evidence/steps/help flow in the main
 * column; it collapses to a single column (the documented reading order) on
 * mobile and in the printable passport.
 *
 * DO_NOT_DIY suppresses the steps section (enforced here and in NextSteps).
 * `showPassportLink` offers a printable passport (hidden in the passport view
 * itself to avoid recursion).
 */
export default function DiagnosisReport({
  report,
  showPassportLink = true,
  twoColumn = true,
}: {
  report: Report;
  showPassportLink?: boolean;
  twoColumn?: boolean;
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

  const chrome = (
    <div className="flex flex-wrap items-center gap-2 text-xs">
      {report.is_fixture && (
        <Pill tone="warning">
          Sample data (fixture) — illustrative, not measured
        </Pill>
      )}
      <Pill tone="neutral">
        {report.category_label} · {MODE_LABEL[report.mode]}
      </Pill>
      {showPassportLink && (
        <Button
          variant="secondary"
          onClick={openPassport}
          className="ml-auto !px-3 !py-1.5 !text-xs print:hidden"
        >
          Save / print ↗
        </Button>
      )}
    </div>
  );

  const verdict = <VerdictBanner safety={report.safety} />;
  const odds = <OutcomeOdds outcome={report.outcome} stats={report.stats} />;
  const prose = (
    <section className="space-y-2">
      <ExplanationModeBadge mode={report.mode} />
      {report.headline && (
        <h2 className="text-base font-bold">{report.headline}</h2>
      )}
      {report.summary && <p className="text-sm text-ink">{report.summary}</p>}
    </section>
  );
  const whatWeNoticed = report.evidence && (
    <WhatWeNoticed evidence={report.evidence} />
  );
  const causes = (
    <CausesList causes={report.causes} onCiteClick={setHighlightedCaseId} />
  );
  const explorer = (
    <EvidenceExplorer report={report} highlightedCaseId={highlightedCaseId} />
  );
  const steps = !isHardStop && (
    <NextSteps steps={report.next_steps} verdict={report.safety.verdict} />
  );
  // Guided repair: offered whenever DIY is permitted; the entry itself gates on
  // the verdict (restricted for CHECK_FIRST) and the server re-checks eligibility.
  const guidedRepair = !isHardStop && (report.next_steps?.length ?? 0) > 0 && (
    <GuidedRepairEntry report={report} />
  );
  const help = <HelpSection help={report.help} category={report.category} />;
  const limitations = <Limitations items={report.limitations} />;
  const attribution = (
    <section className="border-t border-line pt-3 text-xs text-muted">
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
  );

  // Single column: the documented reading order (also used for print/passport).
  if (!twoColumn) {
    return (
      <div className="space-y-6">
        {chrome}
        {verdict}
        {prose}
        {whatWeNoticed}
        {odds}
        {causes}
        {explorer}
        {steps}
        {guidedRepair}
        {help}
        {limitations}
        {attribution}
      </div>
    );
  }

  // Desktop: sticky left rail (verdict + odds) beside the evidence flow.
  return (
    <div className="space-y-6">
      {chrome}
      <div className="md:grid md:grid-cols-[20rem_1fr] md:items-start md:gap-6">
        <div className="space-y-6 md:sticky md:top-20">
          {verdict}
          <div className="hidden md:block">{odds}</div>
        </div>
        <div className="mt-6 space-y-6 md:mt-0">
          {prose}
          {whatWeNoticed}
          {/* Odds read inline on mobile (where the rail is stacked away). */}
          <div className="md:hidden">{odds}</div>
          {causes}
          {explorer}
          {steps}
          {guidedRepair}
          {help}
          {limitations}
        </div>
      </div>
      {attribution}
    </div>
  );
}
