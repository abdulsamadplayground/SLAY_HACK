import type { DiagnosisReport } from "../types/report.ts";

// The passport view (/passport) renders whichever report the user last opened
// "Save / print" on. Stored in sessionStorage so a full-page navigation (and the
// browser's print dialog) keeps it, without threading large objects through the
// router. Cleared when the tab closes.

const KEY = "fixfirst:passport";

export function setPassportReport(report: DiagnosisReport): void {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(report));
  } catch {
    /* storage may be unavailable (private mode); passport just won't persist */
  }
}

export function getPassportReport(): DiagnosisReport | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as DiagnosisReport) : null;
  } catch {
    return null;
  }
}
