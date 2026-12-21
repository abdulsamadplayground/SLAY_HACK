// Thin API client. In development, Vite proxies /api to the FastAPI backend
// (see vite.config.ts). Every call degrades gracefully when the backend is
// absent — the app must stay usable in template/offline mode.

import type { ApiDiagnosisReport, IntakeRequest } from "../types/apiReport.ts";

export interface HealthStatus {
  ok: boolean;
  detail: string;
}

export async function getHealth(signal?: AbortSignal): Promise<HealthStatus> {
  try {
    const res = await fetch("/api/health", { signal });
    if (!res.ok) {
      return { ok: false, detail: `API responded ${res.status}` };
    }
    return { ok: true, detail: "API reachable" };
  } catch {
    return { ok: false, detail: "API not reachable (template mode)" };
  }
}

/** Raised when the API is reachable but returns a non-2xx response. */
export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/**
 * Submit an intake and get a diagnosis report (POST /api/cases, JSON).
 * The backend accepts text + already-extracted photo/audio flags + OCR text;
 * raw media upload/extraction is S8 and is not sent here.
 */
export async function postCase(
  intake: IntakeRequest,
  signal?: AbortSignal,
): Promise<ApiDiagnosisReport> {
  let res: Response;
  try {
    res = await fetch("/api/cases", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(intake),
      signal,
    });
  } catch (e) {
    if ((e as Error)?.name === "AbortError") throw e;
    throw new ApiError("Could not reach the diagnosis service.", 0);
  }
  if (!res.ok) {
    let detail = `The diagnosis service returned ${res.status}.`;
    try {
      const body = (await res.json()) as { detail?: unknown };
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      /* non-JSON error body; keep the generic message */
    }
    throw new ApiError(detail, res.status);
  }
  return (await res.json()) as ApiDiagnosisReport;
}
