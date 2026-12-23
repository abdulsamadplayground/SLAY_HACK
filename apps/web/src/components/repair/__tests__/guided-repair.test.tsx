import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import GuidedRepairEntry from "../GuidedRepairEntry.tsx";
import SafetyStatusIndicator from "../SafetyStatusIndicator.tsx";
import RepairProgress from "../RepairProgress.tsx";
import RepairStepPanel from "../RepairStepPanel.tsx";
import RepairSummaryView from "../RepairSummaryView.tsx";
import AgentTranscript from "../AgentTranscript.tsx";
import ExpertHandoff from "../ExpertHandoff.tsx";
import { CameraFallbackView } from "../CameraFeed.tsx";
import type {
  AgentTurn,
  DiagnosisReport,
  NearbyResult,
  RepairStep,
  RepairSummary,
  Verdict,
} from "../../../types/report.ts";

function report(verdict: Verdict, withSteps = true): DiagnosisReport {
  return {
    mode: "template",
    category: "vacuum_cleaner",
    category_label: "Vacuum cleaner",
    safety: { verdict },
    outcome: { abstained: true },
    stats: { n: 0, outcome_counts: { fixed: 0, repairable: 0, end_of_life: 0 } },
    causes: [],
    similar_cases: [],
    next_steps: withSteps
      ? [{ action_id: "vac_empty_clear", text: "Empty it" }]
      : [],
    limitations: [],
  };
}

describe("GuidedRepairEntry gating", () => {
  it("shows the start button for SAFE_TO_TRY", () => {
    const html = renderToStaticMarkup(
      <GuidedRepairEntry report={report("SAFE_TO_TRY")} />,
    );
    expect(html).toContain("Start Guided Repair");
    expect(html).not.toContain("unavailable");
  });

  it("labels the restricted CHECK_FIRST entry", () => {
    const html = renderToStaticMarkup(
      <GuidedRepairEntry report={report("CHECK_FIRST")} />,
    );
    expect(html).toContain("Start guided checks");
    expect(html).toContain("preliminary checks");
  });

  it("blocks DO_NOT_DIY with no start button", () => {
    const html = renderToStaticMarkup(
      <GuidedRepairEntry report={report("DO_NOT_DIY")} />,
    );
    expect(html).toContain("unavailable");
    expect(html).not.toContain("Start Guided Repair");
  });
});

describe("presentational pieces", () => {
  it("SafetyStatusIndicator shows the verdict and mode", () => {
    const html = renderToStaticMarkup(
      <SafetyStatusIndicator verdict="SAFE_TO_TRY" mode="scripted" />,
    );
    expect(html).toContain("Safe to try");
    expect(html).toContain("Offline guide");
  });

  it("SafetyStatusIndicator surfaces a hazard flag", () => {
    const html = renderToStaticMarkup(
      <SafetyStatusIndicator verdict="CHECK_FIRST" safetyFlag />,
    );
    expect(html).toContain("flagged a possible hazard");
  });

  it("RepairProgress renders the step count", () => {
    const html = renderToStaticMarkup(
      <RepairProgress progress={{ total: 4, completed: 1, current: 2 }} />,
    );
    expect(html).toContain("Step 2 of 4");
  });

  it("RepairStepPanel shows instruction and stop conditions", () => {
    const step: RepairStep = {
      id: "s",
      repair_session_id: "x",
      action_id: "vac_empty_clear",
      instruction: "Empty the dust container",
      preconditions: ["Unplugged"],
      expected_observation: "",
      stop_conditions: ["It is cracked"],
      status: "active",
      verification_result: "not_applicable",
      user_confirmation: false,
    };
    const html = renderToStaticMarkup(<RepairStepPanel step={step} />);
    expect(html).toContain("Empty the dust container");
    expect(html).toContain("Stop if:");
    expect(html).toContain("It is cracked");
  });

  it("AgentTranscript renders messages", () => {
    const turns: AgentTurn[] = [
      {
        intent: "instruction",
        message: "Empty the bin",
        requested_view: null,
        proposed_action_id: "vac_empty_clear",
        verification_status: "not_applicable",
        reasoning_summary: "",
        safety_flag: false,
        source: "scripted",
      },
    ];
    const html = renderToStaticMarkup(<AgentTranscript turns={turns} />);
    expect(html).toContain("Empty the bin");
  });

  it("RepairSummaryView records the user's own result separately", () => {
    const summary: RepairSummary = {
      session_id: "s",
      status: "COMPLETED",
      completion_status: "completed",
      safety_verdict: "SAFE_TO_TRY",
      session_mode: "scripted",
      steps_total: 2,
      steps_attempted: 2,
      steps_completed: 2,
      steps_unresolved: 0,
      outcome_reported_by_user: false,
      ai_verified_steps: 0,
      steps: [],
      nearby_shops: null,
      expert_handoff: true,
    };
    const html = renderToStaticMarkup(<RepairSummaryView summary={summary} />);
    expect(html).toContain("still not working");
    expect(html).toContain("2 / 2");
  });
});

describe("no-camera fallback + expert hand-off", () => {
  it("CameraFallbackView offers a file chooser", () => {
    const html = renderToStaticMarkup(
      <CameraFallbackView
        inputId="f"
        fileName={null}
        onFile={() => {}}
        reason="No camera here"
      />,
    );
    expect(html).toContain("No camera available");
    expect(html).toContain("Choose a photo");
    expect(html).toContain('type="file"');
  });

  it("ExpertHandoff renders the hand-off message and nearby shops", () => {
    const shops: NearbyResult = {
      postcode: "SW1A 1AA",
      category: "vacuum_cleaner",
      shops: [
        {
          name: "Fix It Ltd",
          kind: "Electronics repair",
          distance_km: 0.5,
          address: "1 High St",
          osm_url: "https://www.openstreetmap.org/node/1",
          lat: 51.5,
          lon: -0.12,
        },
      ],
      source: "openstreetmap",
      attribution: "© OSM",
      status: "ok",
    };
    const html = renderToStaticMarkup(
      <ExpertHandoff
        category="vacuum_cleaner"
        message="Let an expert take over."
        shops={shops}
      />,
    );
    expect(html).toContain("Let an expert take it from here");
    expect(html).toContain("Let an expert take over.");
    expect(html).toContain("Fix It Ltd");
    expect(html).toContain("Find repair shops near you"); // reused NearbyShops
  });
});
