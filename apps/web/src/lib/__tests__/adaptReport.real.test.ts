import { describe, it, expect } from "vitest";
import { adaptReport } from "../adaptReport.ts";
import { sum } from "../report.ts";
import type { ApiDiagnosisReport } from "../../types/apiReport.ts";
// Real responses captured verbatim from POST /api/cases (template mode).
import realTextOnly from "./fixtures/api_text_only.json";
import realDoNotDiy from "./fixtures/api_do_not_diy.json";

// Guards against field-name drift: the adapter must map the REAL contract
// (candidate_causes/safe_steps/object-help/evidence) without throwing. A 200
// with a valid report must always render.
describe("adaptReport against real captured API responses", () => {
  it("maps the real text-only (abstain, template) response without throwing", () => {
    const ui = adaptReport(realTextOnly as unknown as ApiDiagnosisReport);
    expect(ui.safety.verdict).toBe("SAFE_TO_TRY");
    expect(ui.mode).toBe("template");
    expect(ui.outcome.abstained).toBe(true);
    expect(ui.outcome.probabilities).toBeUndefined();
    // safe_steps -> next_steps (not DO_NOT_DIY)
    expect(ui.next_steps && ui.next_steps.length).toBeGreaterThan(0);
    expect(ui.next_steps?.[0].action_id).toBeTruthy();
    // help objects mapped to links with urls
    expect(ui.help?.[0].url).toContain("http");
    // empty similar_cases -> empty, honest explorer
    expect(ui.stats.n).toBe(0);
    expect(ui.causes).toEqual([]);
  });

  it("maps the real DO_NOT_DIY response: no steps, escalation surfaced", () => {
    const ui = adaptReport(realDoNotDiy as unknown as ApiDiagnosisReport);
    expect(ui.safety.verdict).toBe("DO_NOT_DIY");
    expect(ui.next_steps).toEqual([]);
    // escalation[] becomes the verdict reason (or emergency text)
    expect(ui.safety.reason || ui.safety.emergency).toMatch(/battery/i);
    expect(ui.safety.rule_id).toBe("battery_hazard");
  });
});

// A richer real-shape payload (populated causes/cases/steps) to exercise the
// mappings the template-mode captures leave empty.
const richReal: ApiDiagnosisReport = {
  request_id: "r-rich",
  category: "vacuum_cleaner",
  mode: "llm",
  verdict: "SAFE_TO_TRY",
  emergency: false,
  headline: "Likely a blockage or filter",
  summary: "Most similar repairs were simple cleaning fixes.",
  outcome: {
    abstained: false,
    calibrated: true,
    basis: "model",
    note: "Calibrated model estimate.",
    sample_size: 120,
    probabilities: { fixed: 0.6, repairable: 0.25, end_of_life: 0.15 },
  },
  similar_cases: [
    { case_id: "A1", snippet: "hose clog", category: "vacuum_cleaner", country: "GBR", year: 2023, outcome: "fixed", barrier: "", similarity: 0.9 },
    { case_id: "A2", snippet: "filter", category: "vacuum_cleaner", country: "", year: null, outcome: "fixed", barrier: "", similarity: 0.8 },
    { case_id: "A3", snippet: "motor gone", category: "vacuum_cleaner", country: "USA", year: 2021, outcome: "end_of_life", barrier: "No spare part available", similarity: 0.7 },
  ],
  candidate_causes: [
    { text: "Blocked hose or filter", supporting_case_ids: ["A1", "A2"] },
    { text: "", supporting_case_ids: [] },
  ],
  safe_steps: [
    { action_id: "vac_clear", text: "Clear the hose.", preconditions: ["Unplugged"], stop_if: ["Burning smell"] },
  ],
  escalation: [],
  help: [{ name: "Repair Café", url: "https://repaircafe.org", kind: "community", note: "free" }],
  limitations: ["Estimates, not guarantees."],
  evidence: { text: "no media", photos: [], audio: null },
  safety_rule_ids: [],
  provenance: { model_version: "m1", index_version: "i1", data_stamp: "ORA v0.3" },
  disclaimer: "Guidance, not a certified inspection.",
};

describe("adaptReport against a rich real-shape payload", () => {
  it("maps candidate_causes[].text to cited causes (drops blank causes)", () => {
    const ui = adaptReport(richReal);
    expect(ui.causes).toHaveLength(1);
    expect(ui.causes[0].title).toBe("Blocked hose or filter");
    expect(ui.causes[0].supporting_case_ids).toEqual(["A1", "A2"]);
  });

  it("derives Evidence Explorer aggregates from similar_cases (sum===n)", () => {
    const ui = adaptReport(richReal);
    expect(ui.stats.outcome_counts.fixed).toBe(2);
    expect(ui.stats.outcome_counts.end_of_life).toBe(1);
    expect(sum(ui.stats.outcome_counts)).toBe(ui.stats.n);
    expect(ui.stats.barrier_counts).toEqual({ "No spare part available": 1 });
  });

  it("keeps the odds' own sample_size and predicted outcome", () => {
    const ui = adaptReport(richReal);
    expect(ui.outcome.sample_size).toBe(120);
    expect(ui.outcome.predicted).toBe("fixed");
  });

  it("maps safe_steps[].text/preconditions/stop_if to next steps", () => {
    const ui = adaptReport(richReal);
    expect(ui.next_steps?.[0].text).toBe("Clear the hose.");
    expect(ui.next_steps?.[0].preconditions).toEqual(["Unplugged"]);
    expect(ui.next_steps?.[0].stop_if).toEqual(["Burning smell"]);
  });
});

// Tolerance: a partial/degraded payload must not throw.
describe("adaptReport tolerates missing fields", () => {
  it("handles an almost-empty report", () => {
    const ui = adaptReport({ request_id: "x" } as unknown as ApiDiagnosisReport);
    expect(ui.safety.verdict).toBe("CHECK_FIRST");
    expect(ui.causes).toEqual([]);
    expect(ui.next_steps).toEqual([]);
    expect(ui.help).toEqual([]);
    expect(ui.stats.n).toBe(0);
    expect(ui.outcome.abstained).toBe(true);
  });
});
