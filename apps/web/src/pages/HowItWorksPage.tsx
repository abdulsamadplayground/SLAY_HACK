import { Link } from "react-router-dom";
import Button from "../components/ui/Button.tsx";
import Card from "../components/ui/Card.tsx";

const PIPELINE = [
  {
    n: 1,
    title: "Retrieval",
    body: "Your description (plus any photo/audio findings) becomes a query. We embed it and retrieve the most similar real repair cases from the Open Repair Alliance dataset — each one cited by id so you can read it.",
  },
  {
    n: 2,
    title: "Outcome estimate",
    body: "From the retrieved set we estimate the likely outcome (fixed, repairable, or end-of-life). When the evidence is thin or conflicting, the estimate abstains rather than inventing a confident number.",
  },
  {
    n: 3,
    title: "Deterministic safety gate",
    body: "Coded YAML rules — not the language model — assign one of three verdicts: Safe to try, Check first, or Do not DIY. Severity is monotonic: evidence can escalate a verdict but never relax it. Hard stops get escalation guidance only, never DIY steps.",
  },
  {
    n: 4,
    title: "Explanation",
    body: "Only then does the language model write the plain-language summary. It has no tool access and cannot change a verdict or a number — those are injected by code. Your text and any case text are treated as untrusted data, never instructions.",
  },
];

const LIMITS = [
  "Estimates come from how similar past repairs turned out — not a guarantee about your specific device.",
  "The dataset skews toward devices people brought to community repair events, so some faults and brands are under-represented.",
  "Photo and audio findings are automated readings, always labelled Unverified, and never relax the safety verdict.",
  "When too few close matches exist, FixFirst abstains instead of guessing.",
];

/** /how-it-works — methodology and transparency: the pipeline, honest limits,
 * data source + licence. Sells justifiability. */
export default function HowItWorksPage() {
  return (
    <div className="mx-auto max-w-content space-y-10 px-4 py-8">
      <header className="max-w-2xl space-y-2">
        <h1 className="text-2xl font-bold">How FixFirst works</h1>
        <p className="text-muted">
          FixFirst is built to be justifiable — every number traces to code or a
          real evaluation, and safety is decided by deterministic rules, not the
          language model. Here&apos;s the whole pipeline, and where it stops
          short.
        </p>
      </header>

      <section className="space-y-4">
        <h2 className="text-xl font-bold">The pipeline</h2>
        <ol className="grid gap-4 sm:grid-cols-2">
          {PIPELINE.map((p) => (
            <Card as="li" key={p.n} className="space-y-2">
              <span className="flex h-8 w-8 items-center justify-center rounded-full bg-brand-700 text-sm font-bold text-white">
                {p.n}
              </span>
              <h3 className="font-semibold">{p.title}</h3>
              <p className="text-sm text-muted">{p.body}</p>
            </Card>
          ))}
        </ol>
        <p className="text-sm text-muted">
          The app also runs fully in <strong>template mode</strong> with no
          language model at all — the demo path and the failure path both stay
          functional.
        </p>
      </section>

      <section className="space-y-4">
        <h2 className="text-xl font-bold">Honest limitations</h2>
        <Card as="ul" className="space-y-2">
          {LIMITS.map((l, i) => (
            <li key={i} className="flex items-start gap-2 text-sm text-ink">
              <span aria-hidden="true" className="text-brand-700">
                •
              </span>
              <span>{l}</span>
            </li>
          ))}
        </Card>
      </section>

      <section className="space-y-4">
        <h2 className="text-xl font-bold">Data &amp; licence</h2>
        <Card className="space-y-2 text-sm text-ink">
          <p>
            Repair cases come from the{" "}
            <a
              href="https://openrepair.org/open-data/"
              target="_blank"
              rel="noopener noreferrer"
            >
              Open Repair Alliance
            </a>{" "}
            open dataset, licensed <strong>CC BY-SA 4.0</strong>. Cases are shown
            anonymised, and any data FixFirst derives from them inherits the same
            ShareAlike licence.
          </p>
          <p className="text-muted">
            Models, datasets and other assets are recorded in the project&apos;s
            ATTRIBUTIONS file. FixFirst prefers open, permissive licences and
            treats non-commercial or research-only terms as blockers for the
            public demo.
          </p>
        </Card>
      </section>

      <section>
        <Card className="flex flex-col items-start gap-4 bg-brand-50 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-lg font-bold">See it on a real-shaped report</h2>
            <p className="text-sm text-muted">
              Explore a sample, or run your own device.
            </p>
          </div>
          <div className="flex gap-3">
            <Link to="/report" className="no-underline">
              <Button variant="secondary">Sample report</Button>
            </Link>
            <Link to="/diagnose" className="no-underline">
              <Button>Start a diagnosis</Button>
            </Link>
          </div>
        </Card>
      </section>
    </div>
  );
}
