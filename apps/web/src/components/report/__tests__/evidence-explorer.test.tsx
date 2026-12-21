import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import OutcomeBars from "../OutcomeBars.tsx";
import BarrierBreakdown from "../BarrierBreakdown.tsx";
import { FIXTURES } from "../../../fixtures/index.ts";
import { OUTCOME_ORDER } from "../../../types/report.ts";
import { sum } from "../../../lib/report.ts";

// S7 acceptance: Evidence Explorer numbers must equal the report JSON exactly.
describe("Evidence Explorer renders numbers straight from stats", () => {
  for (const { id, report } of FIXTURES) {
    const { stats } = report;

    it(`${id}: outcome bars show each count of n`, () => {
      const html = renderToStaticMarkup(<OutcomeBars stats={stats} />);
      // The sample size n is shown.
      expect(html).toContain(`${stats.n}`);
      // Each outcome count appears exactly as in the JSON, against n
      // (asserted via the contiguous aria-label on each bar).
      for (const o of OUTCOME_ORDER) {
        const count = stats.outcome_counts[o];
        expect(html).toContain(`${count} of ${stats.n} cases`);
      }
    });

    it(`${id}: barrier breakdown matches stats (or renders nothing)`, () => {
      const html = renderToStaticMarkup(<BarrierBreakdown stats={stats} />);
      if (!stats.barrier_counts) {
        expect(html).toBe("");
      } else {
        const total = sum(stats.barrier_counts);
        expect(html).toContain(`${total} end-of-life cases`);
        for (const [label, count] of Object.entries(stats.barrier_counts)) {
          expect(html).toContain(label);
          expect(html).toContain(`${count}`);
        }
      }
    });
  }
});

// The fixtures must be internally consistent so the bars never misrepresent.
describe("fixtures are internally consistent", () => {
  for (const { id, report } of FIXTURES) {
    const { stats } = report;

    it(`${id}: outcome_counts sum to n`, () => {
      expect(sum(stats.outcome_counts)).toBe(stats.n);
    });

    it(`${id}: barrier_counts (if present) sum to end_of_life count`, () => {
      if (stats.barrier_counts) {
        expect(sum(stats.barrier_counts)).toBe(stats.outcome_counts.end_of_life);
      }
    });

    it(`${id}: every cited case_id exists in similar_cases`, () => {
      const ids = new Set(report.similar_cases.map((c) => c.case_id));
      for (const cause of report.causes) {
        for (const cid of cause.supporting_case_ids) {
          expect(ids.has(cid)).toBe(true);
        }
      }
    });

    it(`${id}: DO_NOT_DIY reports carry no next steps / action_ids`, () => {
      if (report.safety.verdict === "DO_NOT_DIY") {
        expect(report.next_steps ?? []).toHaveLength(0);
      }
    });
  }
});
