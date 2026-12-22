// Thin API client. In development, Vite proxies /api to the FastAPI backend
// (see vite.config.ts). Every call degrades gracefully when the backend is
// absent — the app must stay usable in template/offline mode.

import type { ApiDiagnosisReport, IntakeRequest } from "../types/apiReport.ts";
import type { NearbyResult } from "../types/report.ts";
import type { IntakeSubmission } from "./intakeLimits.ts";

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

/** Map an API error status to a friendly, user-facing message. */
export function friendlyError(status: number): string {
  switch (status) {
    case 0:
      return "We couldn't reach the diagnosis service. Check it's running, or view a sample report below.";
    case 400:
      return "Please check your entry — a category is required, and you can attach at most 3 photos and 1 audio clip.";
    case 413:
      return "Those files are too large. Keep each photo under 8 MB, audio under 10 MB, and the total under 28 MB.";
    case 415:
      return "Only JPEG or PNG photos and standard audio clips are accepted.";
    case 422:
      return "We couldn't process that input. Please adjust your description and try again.";
    default:
      return `The diagnosis service returned an error (${status}). Please try again.`;
  }
}

async function readReport(res: Response): Promise<ApiDiagnosisReport> {
  if (!res.ok) {
    throw new ApiError(friendlyError(res.status), res.status);
  }
  return (await res.json()) as ApiDiagnosisReport;
}

function networkError(e: unknown): never {
  if ((e as Error)?.name === "AbortError") throw e;
  throw new ApiError(friendlyError(0), 0);
}

/**
 * Submit a text-only intake as JSON (POST /api/cases).
 * Used when the user attached no photos/audio.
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
    networkError(e);
  }
  return readReport(res);
}

/**
 * Live "repair shops near me" lookup (GET /api/nearby). Additive and lazy —
 * called only after the user types a postcode, never during a diagnosis. The
 * backend always answers 200 with a valid NearbyResult (failures carry a non-"ok"
 * status), so a reachable API needs no try/catch here; a *network* failure
 * (API down) throws an ApiError so the UI can fall back to the static links.
 */
export async function fetchNearby(
  postcode: string,
  category: string,
  signal?: AbortSignal,
): Promise<NearbyResult> {
  const qs = new URLSearchParams({ postcode, category });
  let res: Response;
  try {
    res = await fetch(`/api/nearby?${qs.toString()}`, { signal });
  } catch (e) {
    networkError(e);
  }
  if (!res.ok) {
    throw new ApiError(friendlyError(res.status), res.status);
  }
  return (await res.json()) as NearbyResult;
}

/**
 * Build the multipart body for an intake with media. The server routes files by
 * content-type (image/* vs audio/*), so the field names are only for clarity.
 */
export function buildCaseFormData(submission: IntakeSubmission): FormData {
  const fd = new FormData();
  fd.append("category", submission.category);
  fd.append("text", submission.text);
  submission.photos.forEach((p, i) => fd.append("photo", p, p.name || `photo-${i}`));
  if (submission.audio) {
    fd.append("audio", submission.audio, submission.audio.name || "audio");
  }
  return fd;
}

/**
 * Submit an intake WITH media as multipart/form-data (POST /api/cases). The
 * backend EXIF-strips images, runs the extractors, and returns findings in
 * report.evidence. Content-Type/boundary is set by the browser — do not set it.
 */
export async function postCaseMultipart(
  submission: IntakeSubmission,
  signal?: AbortSignal,
): Promise<ApiDiagnosisReport> {
  let res: Response;
  try {
    res = await fetch("/api/cases", {
      method: "POST",
      body: buildCaseFormData(submission),
      signal,
    });
  } catch (e) {
    networkError(e);
  }
  return readReport(res);
}
