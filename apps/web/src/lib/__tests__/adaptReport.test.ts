import { describe, it, expect } from "vitest";
import { adaptReport } from "../adaptReport.ts";
import { sum } from "../report.ts";
import type { ApiDiagnosisReport } from "../../types/apiReport.ts";

const base: ApiDiagnosisReport = {
  request_id: "req-1",
  category: "vacuum_cleaner",
  mode: "template",
  verdict: "SAFE_TO_TRY",
  emergency: false,
  headline: "Likely a blockage",
  summary: "Suction loss usually traces to a clog or filter.",
  outcome: {
    abstained: false,
    calibrated: true,
    basis: "model",
    sample_size: 128,
    probabilities: { fixed: 0.58, repairable: 0.27, end_of_life: 0.15 },
    note: "Calibrated model estimate.",
  },
  similar_cases: [
    { case_id: "C1", snippet: "hose clog", country: "GBR", year: 2023, outcome: "fixed", similarity: 0.9 },
    { case_id: "C2", snippet: "filter", country: "USA", year: 2022, outcome: "fixed", similarity: 0.8 },
    { case_id: "C3", snippet: "motor", country: "GBR", year: 2021, outcome: "end_of_life", barrier: "No spare part available", similarity: 0.7 },
  ],
  candidate_causes: [{ text: "Blocked hose", supporting_case_ids: ["C1"] }],
  safe_steps: [{ action_id: "a1", text: "Unplug first" }],
  escalation: [],
  help: [
    { name: "Repair Café", url: "https://repaircafe.org", kind: "community", note: "free help" },
    { name: "Manufacturer support", url: "https://example.com", kind: "manufacturer" },
  ],
  limitations: ["Estimates, not guarantees."],
  evidence: {
    text: "1 photo, 1 audio clip",
    photos: [{ label: "photo", note: "no safety-relevant features detected", unverified: true }],
    audio: { descriptor: "steady hum", note: "8s", unverified: true },
  },
  safety_rule_ids: ["VAC_NO_HARDSTOP"],
  provenance: { data_stamp: "ORA v0.3" },
  disclaimer: "Guidance, not a certified inspection.",
};

describe("adaptReport", () => {
  it("derives stats from similar_cases with sum(outcome_counts) === n", () => {
    const ui = adaptReport(base);
    expect(ui.stats.outcome_counts.fixed).toBe(2);
    expect(ui.stats.outcome_counts.end_of_life).toBe(1);
    expect(sum(ui.stats.outcome_counts)).toBe(ui.stats.n);
    expect(ui.stats.n).toBe(3);
  });

  it("derives barrier counts from end_of_life cases", () => {
    const ui = adaptReport(base);
    expect(ui.stats.barrier_counts).toEqual({ "No spare part available": 1 });
  });

  it("carries odds sample_size separately from the retrieved count", () => {
    const ui = adaptReport(base);
    expect(ui.outcome.sample_size).toBe(128);
    expect(ui.outcome.predicted).toBe("fixed");
    expect(ui.stats.n).toBe(3);
  });

  it("maps causes, help links, headline/summary and disclaimer", () => {
    const ui = adaptReport(base);
    expect(ui.causes[0].title).toBe("Blocked hose");
    expect(ui.causes[0].supporting_case_ids).toEqual(["C1"]);
    expect(ui.help?.[0].url).toBe("https://repaircafe.org");
    expect(ui.help?.[0].name).toBe("Repair Café — free help");
    expect(ui.help?.[1].name).toBe("Manufacturer support");
    expect(ui.headline).toBe("Likely a blockage");
    expect(ui.disclaimer).toContain("Guidance");
    expect(ui.is_fixture).toBe(false);
  });

  it("passes the evidence block through", () => {
    const ui = adaptReport(base);
    expect(ui.evidence?.photos?.[0].note).toBe(
      "no safety-relevant features detected",
    );
    expect(ui.evidence?.photos?.[0].unverified).toBe(true);
    expect(ui.evidence?.audio?.descriptor).toBe("steady hum");
  });

  it("omits evidence when there are no photo/audio findings", () => {
    const ui = adaptReport({ ...base, evidence: { text: "", photos: [], audio: null } });
    expect(ui.evidence).toBeUndefined();
  });

  it("DO_NOT_DIY drops steps and surfaces escalation as emergency text", () => {
    const danger = adaptReport({
      ...base,
      verdict: "DO_NOT_DIY",
      emergency: true,
      safe_steps: [{ action_id: "a1", text: "should be dropped" }],
      escalation: ["Stop using it now."],
    });
    expect(danger.next_steps).toEqual([]);
    expect(danger.safety.emergency).toBe("Stop using it now.");
  });

  it("abstain carries note and no probabilities", () => {
    const abstain = adaptReport({
      ...base,
      outcome: { abstained: true, basis: "none", sample_size: 2, note: "Too few matches." },
      similar_cases: [],
    });
    expect(abstain.outcome.abstained).toBe(true);
    expect(abstain.outcome.probabilities).toBeUndefined();
    expect(abstain.stats.n).toBe(0);
    expect(abstain.outcome.abstain_reason).toBe("Too few matches.");
  });
});
