import type { HelpLink } from "../../types/report.ts";
import NearbyShops from "./NearbyShops.tsx";
import Section from "./Section.tsx";

/** Real-world help: repair-café links and guides, plus a live OpenStreetMap
 *  "shops near you" lookup. Degrades when absent — the static links stay even
 *  if the live lookup is unreachable. */
export default function HelpSection({
  help,
  category,
}: {
  help?: HelpLink[];
  category?: string;
}) {
  const hasLinks = help && help.length > 0;
  if (!hasLinks && !category) return null;

  return (
    <Section
      title="Where to get help"
      subtitle="Real-world options if you'd rather not do this yourself."
    >
      {hasLinks && (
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
      )}
      {category && <NearbyShops category={category} />}
    </Section>
  );
}
