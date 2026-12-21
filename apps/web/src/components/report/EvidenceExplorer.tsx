import { useEffect, useMemo, useRef, useState } from "react";
import type { DiagnosisReport } from "../../types/report.ts";
import Section from "./Section.tsx";
import OutcomeBars from "./OutcomeBars.tsx";
import BarrierBreakdown from "./BarrierBreakdown.tsx";
import SimilarCaseCard from "./SimilarCaseCard.tsx";
import WhatWeNoticed from "./WhatWeNoticed.tsx";

const ALL = "__all__";

/**
 * Interactive Evidence Explorer (S7, Must). Outcome bars + barrier breakdown
 * read from the report's stats object (numbers match the JSON exactly). The
 * similar-case cards are explorable examples the user can filter by country and
 * year; the aggregate bars always describe the full retrieved set (n), with a
 * note so the two are never confused.
 */
export default function EvidenceExplorer({
  report,
  highlightedCaseId,
}: {
  report: DiagnosisReport;
  highlightedCaseId?: string | null;
}) {
  const { stats, similar_cases, evidence } = report;
  const [country, setCountry] = useState<string>(ALL);
  const [year, setYear] = useState<string>(ALL);
  const refs = useRef<Record<string, HTMLLIElement | null>>({});

  const countries = useMemo(
    () =>
      Array.from(
        new Set(
          similar_cases.map((c) => c.country).filter((v): v is string => !!v),
        ),
      ).sort(),
    [similar_cases],
  );
  const years = useMemo(
    () =>
      Array.from(
        new Set(
          similar_cases
            .map((c) => c.year)
            .filter((v): v is number => v != null),
        ),
      )
        .sort((a, b) => b - a)
        .map(String),
    [similar_cases],
  );

  const visible = useMemo(
    () =>
      similar_cases.filter(
        (c) =>
          (country === ALL || c.country === country) &&
          (year === ALL || String(c.year) === year),
      ),
    [similar_cases, country, year],
  );

  const hasCases = similar_cases.length > 0;

  // When a citation elsewhere is tapped, clear filters so the case is visible,
  // then scroll it into view.
  useEffect(() => {
    if (!highlightedCaseId) return;
    setCountry(ALL);
    setYear(ALL);
    const el = refs.current[highlightedCaseId];
    if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [highlightedCaseId]);

  return (
    <Section
      title="Evidence Explorer"
      subtitle="Explore the real repairs behind these numbers."
    >
      <div className="space-y-5 rounded-lg border border-gray-200 p-3">
        {stats.n > 0 && <OutcomeBars stats={stats} />}
        <BarrierBreakdown stats={stats} />

        <WhatWeNoticed evidence={evidence} />

        {!hasCases && (
          <p className="rounded border border-dashed border-gray-300 p-3 text-sm text-muted">
            No closely matching repair cases were retrieved for this
            description.
          </p>
        )}

        {hasCases && (
        <div>
          <div className="mb-2 flex items-center justify-between">
            <p className="text-sm font-semibold">Example cases</p>
            <p className="text-xs text-muted">
              showing {visible.length} of {similar_cases.length} examples
            </p>
          </div>

          <div className="mb-3 flex flex-wrap gap-2">
            <label className="flex items-center gap-1 text-xs">
              <span className="text-muted">Country</span>
              <select
                value={country}
                onChange={(e) => setCountry(e.target.value)}
                className="tap-target rounded border border-gray-300 px-2 py-1 text-sm"
              >
                <option value={ALL}>All</option>
                {countries.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex items-center gap-1 text-xs">
              <span className="text-muted">Year</span>
              <select
                value={year}
                onChange={(e) => setYear(e.target.value)}
                className="tap-target rounded border border-gray-300 px-2 py-1 text-sm"
              >
                <option value={ALL}>All</option>
                {years.map((y) => (
                  <option key={y} value={y}>
                    {y}
                  </option>
                ))}
              </select>
            </label>
            {(country !== ALL || year !== ALL) && (
              <button
                type="button"
                onClick={() => {
                  setCountry(ALL);
                  setYear(ALL);
                }}
                className="tap-target rounded border border-gray-300 px-2 py-1 text-xs"
              >
                Clear
              </button>
            )}
          </div>

          {visible.length === 0 ? (
            <p className="rounded border border-dashed border-gray-300 p-3 text-sm text-muted">
              No example cases match these filters.
            </p>
          ) : (
            <ul className="space-y-2">
              {visible.map((c) => (
                <SimilarCaseCard
                  key={c.case_id}
                  c={c}
                  highlighted={c.case_id === highlightedCaseId}
                  ref={(el) => {
                    refs.current[c.case_id] = el;
                  }}
                />
              ))}
            </ul>
          )}

          <p className="mt-2 text-xs text-muted">
            {stats.n > 0 && (
              <>
                The bars above describe the {stats.n.toLocaleString()} retrieved
                cases with a known outcome; the examples are a readable sample
                you can filter.{" "}
              </>
            )}
            Case data: Open Repair Alliance (CC BY-SA 4.0), shown anonymised.
          </p>
        </div>
        )}
      </div>
    </Section>
  );
}
