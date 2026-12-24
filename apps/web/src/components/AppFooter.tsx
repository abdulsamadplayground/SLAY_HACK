import { Link } from "react-router-dom";

/** Site footer: disclaimer, data licence + attribution, and a repo link. */
export default function AppFooter() {
  return (
    <footer className="border-t border-line bg-white print:hidden">
      <div className="mx-auto max-w-content px-4 py-6 text-xs text-muted">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="max-w-md space-y-1">
            <p className="font-semibold text-ink">FixFirst</p>
            <p>
              Guidance, not a certified inspection. Always unplug a device before
              inspecting it, and stop if anything looks unsafe.
            </p>
          </div>
          <nav aria-label="Footer" className="flex flex-wrap gap-x-4 gap-y-1">
            <Link to="/diagnose" className="text-muted no-underline hover:text-ink">
              Diagnose
            </Link>
            <Link
              to="/how-it-works"
              className="text-muted no-underline hover:text-ink"
            >
              How it works
            </Link>
            <Link to="/report" className="text-muted no-underline hover:text-ink">
              Sample report
            </Link>
            <a
              href="https://github.com/abdulsamadplayground/SLAY_HACK"
              target="_blank"
              rel="noopener noreferrer"
              className="text-muted hover:text-ink"
            >
              Source (repo)
            </a>
          </nav>
        </div>
        <p className="mt-4 border-t border-line pt-4">
          Repair cases from the{" "}
          <a
            href="https://openrepair.org/open-data/"
            target="_blank"
            rel="noopener noreferrer"
          >
            Open Repair Alliance
          </a>{" "}
          (CC BY-SA 4.0), shown anonymised. Derived data inherits ShareAlike.
        </p>
      </div>
    </footer>
  );
}
