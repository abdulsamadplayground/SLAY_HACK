import type { DiagnosisReport } from "../types/report.ts";
import vacuumSafe from "./vacuum_safe.json";
import powerToolDanger from "./power_tool_danger.json";
import kettleAbstain from "./kettle_abstain.json";

// Labelled sample reports used to drive the UI standalone, before the API is
// wired. These are FIXTURES — their numbers are illustrative, not measured, and
// the UI shows a visible "sample data" banner for anything flagged is_fixture.

export interface FixtureEntry {
  id: string;
  label: string;
  report: DiagnosisReport;
}

// JSON infers arrays as number[] where the schema wants tuples (e.g. ci95), so
// each fixture is cast through unknown. The evidence-explorer test guards the
// fields the UI actually depends on.
export const FIXTURES: FixtureEntry[] = [
  {
    id: "vacuum_safe",
    label: "Vacuum · Safe to try",
    report: vacuumSafe as unknown as DiagnosisReport,
  },
  {
    id: "power_tool_danger",
    label: "Power tool · Do not DIY",
    report: powerToolDanger as unknown as DiagnosisReport,
  },
  {
    id: "kettle_abstain",
    label: "Kettle · Check first (abstain)",
    report: kettleAbstain as unknown as DiagnosisReport,
  },
];

export function getFixture(id: string): FixtureEntry {
  return FIXTURES.find((f) => f.id === id) ?? FIXTURES[0];
}
