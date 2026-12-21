import { useState } from "react";
import { Link } from "react-router-dom";
import { postCase, postCaseMultipart, ApiError } from "../lib/api.ts";
import { adaptReport } from "../lib/adaptReport.ts";
import { hasMedia, type IntakeSubmission } from "../lib/intakeLimits.ts";
import type { DiagnosisReport as Report } from "../types/report.ts";
import IntakeForm from "../components/intake/IntakeForm.tsx";
import DiagnosisReport from "../components/report/DiagnosisReport.tsx";
import ReportSkeleton from "../components/report/ReportSkeleton.tsx";

type Phase =
  | { k: "form" }
  | { k: "loading" }
  | { k: "report"; report: Report }
  | { k: "error"; message: string };

/**
 * The app's entry point: describe the fault → submit → see a diagnosis report.
 * Submits JSON to POST /api/cases and renders the adapted report. Degrades
 * gracefully when the backend is unreachable, and keeps the sample reports one
 * tap away so the app always demos.
 */
export default function IntakePage() {
  const [phase, setPhase] = useState<Phase>({ k: "form" });

  async function submit(submission: IntakeSubmission) {
    setPhase({ k: "loading" });
    try {
      // Multipart when the user attached media (server extracts findings);
      // plain JSON for a text-only description. Both are supported by the API.
      const api = hasMedia(submission)
        ? await postCaseMultipart(submission)
        : await postCase({ category: submission.category, text: submission.text });
      setPhase({ k: "report", report: adaptReport(api) });
    } catch (e) {
      const message =
        e instanceof ApiError
          ? e.message
          : "Something went wrong preparing your diagnosis.";
      setPhase({ k: "error", message });
    }
  }

  if (phase.k === "loading") {
    return <ReportSkeleton />;
  }

  if (phase.k === "report") {
    return (
      <div className="space-y-4">
        <button
          type="button"
          onClick={() => setPhase({ k: "form" })}
          className="tap-target text-sm"
        >
          ← Start a new diagnosis
        </button>
        <DiagnosisReport report={phase.report} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <section className="space-y-2">
        <h1 className="text-2xl font-bold">What's wrong with your device?</h1>
        <p className="text-muted">
          Describe the fault and FixFirst retrieves similar real repair cases,
          estimates the likely outcome, and tells you whether it's safe to try —
          grounded in real data, with honest limits.
        </p>
      </section>

      {phase.k === "error" && (
        <div
          role="alert"
          className="rounded-lg border border-verdict-danger bg-verdict-danger-bg p-3 text-sm text-verdict-danger"
        >
          {phase.message}
        </div>
      )}

      <IntakeForm onSubmit={submit} submitting={false} />

      <p className="border-t border-gray-200 pt-4 text-center text-sm text-muted">
        Just exploring?{" "}
        <Link to="/report" className="font-medium">
          View a sample report
        </Link>
      </p>
    </div>
  );
}
