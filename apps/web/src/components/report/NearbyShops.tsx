import { useCallback, useId, useRef, useState } from "react";
import { ApiError, fetchNearby } from "../../lib/api.ts";
import type { NearbyResult } from "../../types/report.ts";
import ShopMap from "./ShopMap.tsx";

/**
 * Live "find repair shops near you" block (OpenStreetMap). Additive and lazy:
 * it calls GET /api/nearby only after the user types a postcode, and the static
 * help links above it stay visible as the fallback. Coarse location only —
 * a postcode, never GPS, and no account.
 */

type Phase = "idle" | "loading" | "done" | "error";

/** Pure presentational view — all state is passed in, so it is trivially
 *  testable (results, empty, and error states) without a DOM driver. */
export function NearbyShopsView({
  inputId,
  postcode,
  onPostcodeChange,
  onSearch,
  phase,
  result,
  error,
}: {
  inputId: string;
  postcode: string;
  onPostcodeChange: (value: string) => void;
  onSearch: () => void;
  phase: Phase;
  result: NearbyResult | null;
  error: string | null;
}) {
  return (
    <div className="mt-4 rounded-xl border border-line bg-white p-4 shadow-card">
      <h3 className="text-sm font-bold">Find repair shops near you</h3>
      <p className="mt-1 text-sm text-muted">
        Enter your postcode to see nearby repair shops from OpenStreetMap. We use
        only your postcode — no exact location, no account.
      </p>

      <form
        className="mt-3 flex flex-wrap items-end gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          onSearch();
        }}
      >
        <div className="flex-1">
          <label htmlFor={inputId} className="block text-xs font-medium text-ink">
            Postcode
          </label>
          <input
            id={inputId}
            type="text"
            inputMode="text"
            autoComplete="postal-code"
            value={postcode}
            onChange={(e) => onPostcodeChange(e.target.value)}
            placeholder="e.g. SW1A 1AA"
            className="mt-1 w-full rounded-lg border border-line px-3 py-2 text-sm text-ink"
          />
        </div>
        <button
          type="submit"
          disabled={phase === "loading" || postcode.trim().length === 0}
          className="tap-target rounded-lg bg-brand-700 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
        >
          {phase === "loading" ? "Searching…" : "Search"}
        </button>
      </form>

      <div aria-live="polite" className="mt-3">
        {phase === "loading" && (
          <p className="text-sm text-muted">Searching OpenStreetMap…</p>
        )}

        {phase === "error" && (
          <p className="text-sm text-danger">
            {error ?? "Couldn't reach the shop lookup."} The links above still work.
          </p>
        )}

        {phase === "done" && result && result.status === "ok" && (
          <>
            {result.shops.some(
              (s) => Number.isFinite(s.lat) && Number.isFinite(s.lon),
            ) && <ShopMap shops={result.shops} />}
            <ul className="space-y-2">
              {result.shops.map((s) => (
                <li
                  key={s.osm_url}
                  className="rounded-lg border border-line px-3 py-2"
                >
                  <a
                    href={s.osm_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-between gap-2 no-underline text-ink hover:text-brand-700"
                  >
                    <span className="min-w-0">
                      <span className="block truncate text-sm font-medium">
                        {s.name}
                      </span>
                      <span className="block text-xs text-muted">
                        {[
                          s.kind,
                          `${s.distance_km.toFixed(1)} km away`,
                          s.address,
                        ]
                          .filter(Boolean)
                          .join(" · ")}
                      </span>
                    </span>
                    <span aria-hidden="true" className="shrink-0 text-brand-700">
                      ↗
                    </span>
                  </a>
                </li>
              ))}
            </ul>
            <p className="mt-2 text-xs text-muted">{result.attribution}</p>
          </>
        )}

        {phase === "done" && result && result.status !== "ok" && (
          <p className="text-sm text-muted">
            {result.note ||
              "No listed repair shops found near that postcode — try a nearby town or city."}
          </p>
        )}
      </div>
    </div>
  );
}

/** Stateful container: owns the postcode input and the lazy lookup. */
export default function NearbyShops({ category }: { category: string }) {
  const inputId = useId();
  const [postcode, setPostcode] = useState("");
  const [phase, setPhase] = useState<Phase>("idle");
  const [result, setResult] = useState<NearbyResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const onSearch = useCallback(() => {
    const pc = postcode.trim();
    if (!pc) return;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setPhase("loading");
    setError(null);
    fetchNearby(pc, category, controller.signal)
      .then((res) => {
        if (controller.signal.aborted) return;
        setResult(res);
        setPhase("done");
      })
      .catch((e: unknown) => {
        if (controller.signal.aborted || (e as Error)?.name === "AbortError") return;
        setError(e instanceof ApiError ? e.message : "The shop lookup failed.");
        setPhase("error");
      });
  }, [postcode, category]);

  return (
    <NearbyShopsView
      inputId={inputId}
      postcode={postcode}
      onPostcodeChange={setPostcode}
      onSearch={onSearch}
      phase={phase}
      result={result}
      error={error}
    />
  );
}
