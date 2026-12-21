import { Link } from "react-router-dom";
import Button from "../components/ui/Button.tsx";
import Card from "../components/ui/Card.tsx";

const STEPS = [
  {
    n: 1,
    title: "Describe the fault",
    body: "Pick a device type and say what's going wrong — add a photo or a short sound clip if it helps.",
  },
  {
    n: 2,
    title: "We match real repairs",
    body: "FixFirst retrieves similar real cases from the Open Repair Alliance and estimates the likely outcome.",
  },
  {
    n: 3,
    title: "Get a safe next step",
    body: "A deterministic safety gate decides whether it's safe to try — with honest limits, never a guess dressed as fact.",
  },
];

const TRUST = [
  {
    icon: "🔎",
    title: "Every number is traceable",
    body: "Percentages and counts are computed from real cases or an evaluation run — the model only writes prose.",
  },
  {
    icon: "🛡️",
    title: "Safety is deterministic",
    body: "Three clear verdicts from coded rules, not the LLM. Hazards can only escalate, never be talked down.",
  },
  {
    icon: "📊",
    title: "Grounded in real data",
    body: "Thousands of anonymised community repair records, cited case-by-case so you can check the evidence.",
  },
];

/** / — product landing: hero + CTA, how-it-works strip, trust highlights. */
export default function HomePage() {
  return (
    <div>
      {/* Hero */}
      <section className="bg-gradient-to-b from-brand-50 to-gray-50">
        <div className="mx-auto max-w-content px-4 py-12 sm:py-16">
          <div className="max-w-2xl">
            <p className="mb-3 inline-flex items-center gap-2 rounded-full bg-white px-3 py-1 text-xs font-semibold text-brand-800 shadow-card">
              Before you bin it — check if it&apos;s fixable
            </p>
            <h1 className="text-3xl font-extrabold leading-tight text-ink">
              Find out if your device is worth repairing — grounded in real
              repairs.
            </h1>
            <p className="mt-4 text-base text-muted">
              Describe a faulty vacuum, power tool or kitchen appliance. FixFirst
              matches similar real repair cases, estimates the likely outcome,
              and runs a deterministic safety check before suggesting anything.
            </p>
            <div className="mt-6 flex flex-wrap items-center gap-3">
              <Link to="/diagnose" className="no-underline">
                <Button size="lg">Start a diagnosis</Button>
              </Link>
              <Link to="/report" className="text-sm font-medium">
                View a sample report
              </Link>
            </div>
            <p className="mt-3 text-xs text-muted">
              Anonymous — no account, no sign-in. Works without a photo or sound.
            </p>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="mx-auto max-w-content px-4 py-12">
        <h2 className="text-xl font-bold">How it works</h2>
        <ol className="mt-4 grid gap-4 sm:grid-cols-3">
          {STEPS.map((s) => (
            <Card as="li" key={s.n} className="space-y-2">
              <span className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-700 text-sm font-bold text-white">
                {s.n}
              </span>
              <h3 className="font-semibold">{s.title}</h3>
              <p className="text-sm text-muted">{s.body}</p>
            </Card>
          ))}
        </ol>
        <p className="mt-4 text-sm">
          <Link to="/how-it-works" className="font-medium">
            Read the full methodology →
          </Link>
        </p>
      </section>

      {/* Trust / explainability */}
      <section className="border-t border-line bg-white">
        <div className="mx-auto max-w-content px-4 py-12">
          <h2 className="text-xl font-bold">Why you can trust the answer</h2>
          <p className="mt-1 max-w-2xl text-sm text-muted">
            FixFirst is built to be justifiable: every claim traces back to code
            or data you can inspect.
          </p>
          <div className="mt-6 grid gap-4 sm:grid-cols-3">
            {TRUST.map((t) => (
              <Card key={t.title} className="space-y-2">
                <span aria-hidden="true" className="text-2xl">
                  {t.icon}
                </span>
                <h3 className="font-semibold">{t.title}</h3>
                <p className="text-sm text-muted">{t.body}</p>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Closing CTA */}
      <section className="mx-auto max-w-content px-4 py-12">
        <Card className="flex flex-col items-start gap-4 bg-brand-50 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-lg font-bold">Ready to check your device?</h2>
            <p className="text-sm text-muted">
              It takes about a minute, and it&apos;s free.
            </p>
          </div>
          <Link to="/diagnose" className="no-underline">
            <Button size="lg">Start a diagnosis</Button>
          </Link>
        </Card>
      </section>
    </div>
  );
}
