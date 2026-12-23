import { describe, it, expect } from "vitest";
import {
  controlsFor,
  entryGate,
  isTerminal,
  needsExpert,
  progress,
  sessionControls,
  stepsRemaining,
} from "../repair.ts";
import type { RepairSession, RepairStep } from "../../types/report.ts";

function step(partial: Partial<RepairStep>): RepairStep {
  return {
    id: "s1",
    repair_session_id: "sess",
    action_id: "vac_empty_clear",
    instruction: "do it",
    preconditions: [],
    expected_observation: "",
    stop_conditions: [],
    status: "pending",
    verification_result: "not_applicable",
    user_confirmation: false,
    ...partial,
  };
}

function session(partial: Partial<RepairSession>): RepairSession {
  return {
    id: "sess",
    case_id: "c",
    status: "READY",
    safety_verdict: "SAFE_TO_TRY",
    category: "vacuum_cleaner",
    postcode: "",
    repair_plan: [],
    current_step_index: null,
    current_step_id: null,
    session_mode: "scripted",
    provider: "scripted",
    outcome_reported_by_user: null,
    completion_status: "",
    nearby_shops: null,
    ...partial,
  };
}

describe("entryGate", () => {
  it("enables full mode for SAFE_TO_TRY", () => {
    const g = entryGate("SAFE_TO_TRY");
    expect(g.enabled).toBe(true);
    expect(g.mode).toBe("full");
  });
  it("enables restricted mode for CHECK_FIRST", () => {
    const g = entryGate("CHECK_FIRST");
    expect(g.enabled).toBe(true);
    expect(g.mode).toBe("restricted");
  });
  it("blocks DO_NOT_DIY", () => {
    const g = entryGate("DO_NOT_DIY");
    expect(g.enabled).toBe(false);
    expect(g.mode).toBe("blocked");
  });
});

describe("progress", () => {
  it("counts completed steps and the current step number", () => {
    const s = session({
      repair_plan: [
        step({ id: "a", status: "completed" }),
        step({ id: "b", status: "active" }),
        step({ id: "c", status: "pending" }),
      ],
      current_step_index: 1,
    });
    const p = progress(s);
    expect(p.total).toBe(3);
    expect(p.completed).toBe(1);
    expect(p.current).toBe(2);
  });
  it("stepsRemaining excludes completed/skipped", () => {
    const s = session({
      repair_plan: [
        step({ id: "a", status: "completed" }),
        step({ id: "b", status: "pending" }),
      ],
    });
    expect(stepsRemaining(s)).toBe(1);
  });
});

describe("controlsFor", () => {
  it("offers Begin from CREATED", () => {
    const c = controlsFor(session({ status: "CREATED" }));
    expect(c[0].event).toBe("ACKNOWLEDGE_SAFETY");
  });
  it("offers Start next step from READY with steps remaining", () => {
    const c = controlsFor(
      session({ status: "READY", repair_plan: [step({ status: "pending" })] }),
    );
    expect(c[0].event).toBe("START_STEP");
  });
  it("offers Finish from READY when no steps remain", () => {
    const c = controlsFor(
      session({ status: "READY", repair_plan: [step({ status: "completed" })] }),
    );
    expect(c[0].event).toBe("COMPLETE");
  });
  it("the Show result control captures a frame", () => {
    const c = controlsFor(session({ status: "WAITING_FOR_USER" }));
    expect(c[0].event).toBe("SUBMIT_RESULT");
    expect(c[0].capturesFrame).toBe(true);
  });
  it("hides 'mark complete' when the last verification was uncertain", () => {
    const c = controlsFor(session({ status: "VISUAL_VERIFICATION" }), "uncertain");
    expect(c.find((x) => x.event === "VERIFY_CONFIRMED")).toBeUndefined();
    expect(c.find((x) => x.event === "REQUEST_CLARIFICATION")).toBeDefined();
  });
  it("offers 'mark complete' when verification is not flagged", () => {
    const c = controlsFor(session({ status: "VISUAL_VERIFICATION" }), "not_applicable");
    expect(c.find((x) => x.event === "VERIFY_CONFIRMED")).toBeDefined();
  });
});

describe("session controls + terminal", () => {
  it("offers pause/escalate/stop while active", () => {
    const c = sessionControls(session({ status: "INSTRUCTION_ACTIVE" }));
    const events = c.map((x) => x.event);
    expect(events).toContain("PAUSE");
    expect(events).toContain("ESCALATE");
    expect(events).toContain("ABANDON");
  });
  it("offers Resume when paused", () => {
    const c = sessionControls(session({ status: "PAUSED" }));
    expect(c[0].event).toBe("RESUME");
  });
  it("offers nothing in a terminal state", () => {
    expect(sessionControls(session({ status: "COMPLETED" }))).toEqual([]);
    expect(isTerminal("ESCALATED")).toBe(true);
  });
  it("needsExpert on escalation", () => {
    expect(needsExpert(session({ status: "ESCALATED" }))).toBe(true);
    expect(needsExpert(session({ status: "READY" }))).toBe(false);
  });
});
