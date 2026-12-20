import { Link } from "react-router-dom";

// Placeholder — the full diagnosis report + Evidence Explorer (S6/S7) renders
// here, driven by labelled fixture JSON.
export default function ReportPage() {
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-bold">Diagnosis report</h1>
      <p className="text-muted">Coming next (S6): rendered from fixture data.</p>
      <Link to="/" className="text-sm">
        ← Back
      </Link>
    </div>
  );
}
