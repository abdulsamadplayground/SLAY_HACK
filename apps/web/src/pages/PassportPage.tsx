import { Link } from "react-router-dom";
import { getPassportReport } from "../lib/passportStore.ts";
import DiagnosisReport from "../components/report/DiagnosisReport.tsx";

/**
 * Diagnosis passport (brief Must): a clean, printable/shareable view of a
 * report. "Print / Save as PDF" uses the browser's print dialog; the app chrome
 * and controls are hidden in print (print:hidden). DO_NOT_DIY still suppresses
 * DIY steps — it reuses the same DiagnosisReport component, which enforces that.
 */
export default function PassportPage() {
  const report = getPassportReport();

  if (!report) {
    return (
      <div className="space-y-3">
        <h1 className="text-xl font-bold">Diagnosis passport</h1>
        <p className="text-muted">
          No report to show yet. Run a diagnosis, then choose “Save / print”.
        </p>
        <Link to="/" className="text-sm">
          ← Start a diagnosis
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between print:hidden">
        <Link to="/" className="text-sm">
          ← Back
        </Link>
        <button
          type="button"
          onClick={() => window.print()}
          className="tap-target rounded-lg bg-verdict-safe px-3 py-2 text-sm font-semibold text-white"
        >
          Print / Save as PDF
        </button>
      </div>

      {/* Print header — only visible on paper. */}
      <div className="hidden print:block">
        <h1 className="text-xl font-bold">FixFirst — Diagnosis passport</h1>
        <p className="text-xs text-muted">
          {report.category_label}
          {report.meta?.request_id && <> · ref {report.meta.request_id}</>}
          {report.meta?.generated_at && <> · {report.meta.generated_at}</>}
        </p>
        <hr className="my-2" />
      </div>

      <DiagnosisReport report={report} showPassportLink={false} />
    </div>
  );
}
