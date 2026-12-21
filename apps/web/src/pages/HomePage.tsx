import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getHealth, type HealthStatus } from "../lib/api.ts";

export default function HomePage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);

  useEffect(() => {
    const ctrl = new AbortController();
    getHealth(ctrl.signal).then(setHealth);
    return () => ctrl.abort();
  }, []);

  return (
    <div className="space-y-6">
      <section className="space-y-2">
        <h1 className="text-2xl font-bold">What's wrong with your device?</h1>
        <p className="text-muted">
          Describe a faulty vacuum, power tool, or small kitchen appliance.
          FixFirst retrieves similar real repair cases, estimates the likely
          outcome, and tells you whether it's safe to try — grounded in real
          data, with honest limits.
        </p>
      </section>

      <section className="rounded-lg border border-gray-200 p-4">
        <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-muted">
          Supported categories
        </h2>
        <ul className="grid grid-cols-1 gap-2">
          <li className="rounded border border-gray-200 px-3 py-2">
            🧹 Vacuum cleaner
          </li>
          <li className="rounded border border-gray-200 px-3 py-2">
            🔧 Power tool
          </li>
          <li className="rounded border border-gray-200 px-3 py-2">
            ☕ Small kitchen appliance
          </li>
        </ul>
      </section>

      <Link
        to="/report"
        className="tap-target flex items-center justify-center rounded-lg bg-verdict-safe px-4 py-3 font-semibold text-white no-underline"
      >
        See an example diagnosis report →
      </Link>

      {/* Intake (text/photo/audio capture) lands in a later S6 slice. */}
      <p className="text-sm text-muted">
        Intake (describe the fault, add photos/audio) is coming next. The
        example report below is built from labelled fixture data.
      </p>

      <HealthBadge health={health} />
    </div>
  );
}

function HealthBadge({ health }: { health: HealthStatus | null }) {
  if (health === null) {
    return <p className="text-xs text-muted">Checking backend…</p>;
  }
  return (
    <p className="text-xs text-muted">
      <span
        className={`mr-1 inline-block h-2 w-2 rounded-full align-middle ${
          health.ok ? "bg-verdict-safe" : "bg-gray-400"
        }`}
        aria-hidden="true"
      />
      Backend: {health.detail}
    </p>
  );
}
