// Thin API client. In development, Vite proxies /api to the FastAPI backend
// (see vite.config.ts). Every call degrades gracefully when the backend is
// absent — the app must stay usable in template/offline mode.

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
