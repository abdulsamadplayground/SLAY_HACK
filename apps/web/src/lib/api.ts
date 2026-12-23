// Thin API client. In development, Vite proxies /api to the FastAPI backend
// (see vite.config.ts). Every call degrades gracefully when the backend is
// absent — the app must stay usable in template/offline mode.

import type { ApiDiagnosisReport, IntakeRequest } from "../types/apiReport.ts";
import type {
  AgentTurn,
  NearbyResult,
  RepairEventType,
  RepairSession,
  RepairSummary,
} from "../types/report.ts";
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

// --- S13 Live Guided Repair ---------------------------------------------------
// Additive session API. The backend state machine is authoritative; these calls
// only start a session, read it, send validated events, request an agent turn
// (optionally with a camera frame), and fetch the summary. A DO_NOT_DIY case is
// refused server-side (403), surfaced here as an ApiError.

async function readJson<T>(res: Response): Promise<T> {
  if (!res.ok) throw new ApiError(friendlyError(res.status), res.status);
  return (await res.json()) as T;
}

/** Start a guided-repair session from a report the client already holds, or a
 *  demo case id. Server re-checks eligibility (403 on DO_NOT_DIY). */
export async function createRepairSession(
  body: { case_id?: string; postcode?: string; report?: unknown },
  signal?: AbortSignal,
): Promise<RepairSession> {
  let res: Response;
  try {
    res = await fetch("/api/sessions", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal,
    });
  } catch (e) {
    networkError(e);
  }
  return readJson<RepairSession>(res);
}

export async function getRepairSession(
  id: string,
  signal?: AbortSignal,
): Promise<RepairSession> {
  let res: Response;
  try {
    res = await fetch(`/api/sessions/${id}`, { signal });
  } catch (e) {
    networkError(e);
  }
  return readJson<RepairSession>(res);
}

/** Send one validated transition event. A disallowed transition returns 409. */
export async function advanceRepairSession(
  id: string,
  event: RepairEventType,
  signal?: AbortSignal,
): Promise<RepairSession> {
  let res: Response;
  try {
    res = await fetch(`/api/sessions/${id}/advance`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ event }),
      signal,
    });
  } catch (e) {
    networkError(e);
  }
  return readJson<RepairSession>(res);
}

/** Request one agent turn. An optional frame (a Blob/File from the camera or a
 *  chosen sample image) is sent as multipart and EXIF-stripped server-side. */
export async function repairTurn(
  id: string,
  opts: { userMessage?: string; frame?: Blob | null },
  signal?: AbortSignal,
): Promise<AgentTurn> {
  let res: Response;
  try {
    if (opts.frame) {
      const fd = new FormData();
      fd.append("user_message", opts.userMessage ?? "");
      fd.append("frame", opts.frame, "frame.jpg");
      res = await fetch(`/api/sessions/${id}/turn`, {
        method: "POST",
        body: fd,
        signal,
      });
    } else {
      res = await fetch(`/api/sessions/${id}/turn`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_message: opts.userMessage ?? "" }),
        signal,
      });
    }
  } catch (e) {
    networkError(e);
  }
  return readJson<AgentTurn>(res);
}

export async function completeRepairSession(
  id: string,
  outcomeReportedByUser: boolean,
  signal?: AbortSignal,
): Promise<RepairSummary> {
  let res: Response;
  try {
    res = await fetch(`/api/sessions/${id}/complete`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ outcome_reported_by_user: outcomeReportedByUser }),
      signal,
    });
  } catch (e) {
    networkError(e);
  }
  return readJson<RepairSummary>(res);
}

export async function getRepairSummary(
  id: string,
  signal?: AbortSignal,
): Promise<RepairSummary> {
  let res: Response;
  try {
    res = await fetch(`/api/sessions/${id}/summary`, { signal });
  } catch (e) {
    networkError(e);
  }
  return readJson<RepairSummary>(res);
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
