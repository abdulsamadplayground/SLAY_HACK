// Pure, UI-agnostic helpers for the guided-repair flow. Kept separate from the
// React components so the gating, progress and control logic are trivially
// testable without a DOM driver (mirrors the NearbyShops split). The backend
// state machine remains authoritative — these only decide what to OFFER.

import type {
  RepairEventType,
  RepairSession,
  RepairState,
  Verdict,
} from "../types/report.ts";

export type EntryMode = "full" | "restricted" | "blocked";

export interface EntryGate {
  enabled: boolean;
  mode: EntryMode;
  label: string;
  reason: string;
}

/** Decide whether (and how) Guided Repair may start, from the verdict alone.
 *  Mirrors the server-side eligibility re-check (spec §5). */
export function entryGate(verdict: Verdict): EntryGate {
  switch (verdict) {
    case "SAFE_TO_TRY":
      return {
        enabled: true,
        mode: "full",
        label: "Start Guided Repair",
        reason: "I can walk you through the safe checks one at a time.",
      };
    case "CHECK_FIRST":
      return {
        enabled: true,
        mode: "restricted",
        label: "Start guided checks",
        reason:
          "We'll only go through the preliminary checks that are safe with the device unplugged.",
      };
    case "DO_NOT_DIY":
    default:
      return {
        enabled: false,
        mode: "blocked",
        label: "Guided Repair unavailable",
        reason:
          "This diagnosis is a hard stop — it isn't safe to repair yourself. Use the professional help options below.",
      };
  }
}

export interface Progress {
  total: number;
  completed: number;
  /** 1-based number of the step in focus, or null when between steps. */
  current: number | null;
}

export function progress(session: RepairSession): Progress {
  const total = session.repair_plan.length;
  const completed = session.repair_plan.filter(
    (s) => s.status === "completed",
  ).length;
  const current =
    session.current_step_index == null ? null : session.current_step_index + 1;
  return { total, completed, current };
}

export function stepsRemaining(session: RepairSession): number {
  return session.repair_plan.filter(
    (s) => s.status === "pending" || s.status === "active",
  ).length;
}

/** The current step, or null. */
export function currentStep(session: RepairSession) {
  if (session.current_step_index == null) return null;
  return session.repair_plan[session.current_step_index] ?? null;
}

export interface Control {
  label: string;
  event: RepairEventType;
  /** primary = the main forward action; secondary = pause/stop/help. */
  kind: "primary" | "danger" | "secondary";
  /** true when this control captures a camera frame before/with the event. */
  capturesFrame?: boolean;
}

/**
 * The controls to OFFER for a given state. This is a curated subset of the
 * backend's full event vocabulary (the server still validates every event); it
 * drives the one-step-at-a-time UX. Verification gating lives on the server:
 * VERIFY_CONFIRMED is only offered, but the server rejects it on uncertainty.
 */
export function controlsFor(
  session: RepairSession,
  lastVerification?: string,
): Control[] {
  const s: RepairState = session.status;
  const remaining = stepsRemaining(session);
  switch (s) {
    case "CREATED":
      return [{ label: "Begin", event: "ACKNOWLEDGE_SAFETY", kind: "primary" }];
    case "SAFETY_CHECK":
      return [
        {
          label: "It's unplugged and cool — continue",
          event: "CONFIRM_SAFETY",
          kind: "primary",
        },
      ];
    case "DEVICE_IDENTIFICATION":
      return [
        { label: "This is my device", event: "CONFIRM_DEVICE", kind: "primary" },
      ];
    case "READY":
      return remaining > 0
        ? [{ label: "Start next step", event: "START_STEP", kind: "primary" }]
        : [{ label: "Finish", event: "COMPLETE", kind: "primary" }];
    case "INSTRUCTION_ACTIVE":
      return [
        { label: "I'm doing it now", event: "AWAIT_USER", kind: "primary" },
      ];
    case "WAITING_FOR_USER":
      return [
        {
          label: "Show the result",
          event: "SUBMIT_RESULT",
          kind: "primary",
          capturesFrame: true,
        },
      ];
    case "VISUAL_VERIFICATION": {
      // Offer "mark done" unless the agent flagged uncertainty/failure.
      const blocked =
        lastVerification === "uncertain" || lastVerification === "failed";
      const out: Control[] = [];
      if (!blocked) {
        out.push({
          label: "Looks done — mark complete",
          event: "VERIFY_CONFIRMED",
          kind: "primary",
        });
      }
      out.push({
        label: "I'm not sure — ask for help",
        event: "REQUEST_CLARIFICATION",
        kind: "secondary",
      });
      return out;
    }
    case "CLARIFICATION_REQUIRED":
      return [
        {
          label: "Show again",
          event: "RETRY_VERIFICATION",
          kind: "primary",
          capturesFrame: true,
        },
      ];
    case "STEP_COMPLETED":
      return [{ label: "Next", event: "STEP_DONE", kind: "primary" }];
    default:
      return [];
  }
}

/** Secondary controls available throughout an active session. */
export function sessionControls(session: RepairSession): Control[] {
  const terminal: RepairState[] = ["COMPLETED", "ABANDONED", "ESCALATED"];
  if (terminal.includes(session.status)) return [];
  const out: Control[] = [];
  if (session.status === "PAUSED") {
    out.push({ label: "Resume", event: "RESUME", kind: "primary" });
  } else {
    out.push({ label: "Pause", event: "PAUSE", kind: "secondary" });
  }
  out.push({ label: "Get expert help", event: "ESCALATE", kind: "danger" });
  out.push({ label: "Stop", event: "ABANDON", kind: "danger" });
  return out;
}

export function isTerminal(status: RepairState): boolean {
  return (
    status === "COMPLETED" || status === "ABANDONED" || status === "ESCALATED"
  );
}

export function needsExpert(session: RepairSession): boolean {
  return session.status === "ESCALATED";
}
