import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { FIXTURES, getFixture } from "../fixtures/index.ts";
import DiagnosisReport from "../components/report/DiagnosisReport.tsx";
import ReportSkeleton from "../components/report/ReportSkeleton.tsx";

/**
 * Example diagnosis report, driven by labelled fixture JSON (src/fixtures/).
 * The fixture switcher lets you preview each verdict state. Wiring to the live
 * API replaces `getFixture(...)` with a fetch once the backend schema lands.
 */
export default function ReportPage() {
  const [selected, setSelected] = useState(FIXTURES[0].id);
  const [loading, setLoading] = useState(true);

  // Simulate the pipeline latency so the loading/skeleton state is exercised.
  useEffect(() => {
    setLoading(true);
    const t = setTimeout(() => setLoading(false), 350);
    return () => clearTimeout(t);
  }, [selected]);

  const entry = getFixture(selected);

  return (
    <div className="mx-auto max-w-content space-y-5 px-4 py-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold">Diagnosis report</h1>
        <Link to="/" className="text-sm">
          ← Home
        </Link>
      </div>

      <fieldset className="rounded-xl border border-line bg-white p-3 shadow-card">
        <legend className="px-1 text-xs font-semibold uppercase tracking-wide text-muted">
          Preview a sample case
        </legend>
        <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Sample case">
          {FIXTURES.map((f) => {
            const active = f.id === selected;
            return (
              <button
                key={f.id}
                type="button"
                role="radio"
                aria-checked={active}
                onClick={() => setSelected(f.id)}
                className={`tap-target rounded-full border px-3 py-1.5 text-sm font-medium transition-colors ${
                  active
                    ? "border-brand-700 bg-brand-700 text-white"
                    : "border-line text-ink hover:border-brand-300 hover:bg-brand-50"
                }`}
              >
                {f.label}
              </button>
            );
          })}
        </div>
      </fieldset>

      {loading ? (
        <ReportSkeleton />
      ) : (
        <DiagnosisReport key={entry.id} report={entry.report} />
      )}
    </div>
  );
}
