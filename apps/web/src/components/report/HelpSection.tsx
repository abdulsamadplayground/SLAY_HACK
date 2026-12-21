import type { HelpLink } from "../../types/report.ts";
import Section from "./Section.tsx";

/** Real-world help: repair-café links and guides. Degrades when absent. */
export default function HelpSection({ help }: { help?: HelpLink[] }) {
  if (!help || help.length === 0) return null;

  return (
    <Section
      title="Where to get help"
      subtitle="Real-world options if you'd rather not do this yourself."
    >
      <ul className="space-y-2">
        {help.map((h, i) =>
          h.url ? (
            <li key={h.url}>
              <a
                href={h.url}
                target="_blank"
                rel="noopener noreferrer"
                className="tap-target flex items-center justify-between gap-2 rounded-xl border border-line bg-white px-4 py-3 no-underline text-ink shadow-card hover:bg-brand-50"
              >
                <span className="text-sm font-medium">{h.name}</span>
                <span aria-hidden="true" className="text-brand-700">
                  ↗
                </span>
              </a>
            </li>
          ) : (
            <li
              key={`help-${i}`}
              className="rounded-xl border border-line bg-white px-4 py-3 text-sm text-ink shadow-card"
            >
              {h.name}
            </li>
          ),
        )}
      </ul>
    </Section>
  );
}
