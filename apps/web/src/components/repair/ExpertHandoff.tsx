import { useId } from "react";
import type { NearbyResult } from "../../types/report.ts";
import NearbyShops, { NearbyShopsView } from "../report/NearbyShops.tsx";

/**
 * Expert hand-off shown on escalation or an unresolved finish. Reuses the
 * existing NearbyShops component: if the server already attached results
 * (from the escalation), they are rendered directly; a fresh postcode search
 * is always offered too so the user can look near a different location.
 */
export default function ExpertHandoff({
  category,
  message,
  shops,
}: {
  category: string;
  message: string;
  shops: NearbyResult | null;
}) {
  const inputId = useId();
  const hasServerShops = Boolean(shops && shops.status === "ok" && shops.shops.length > 0);
  return (
    <section className="space-y-3 rounded-xl border border-brand-200 bg-brand-50/50 p-4">
      <h2 className="text-base font-bold">Let an expert take it from here</h2>
      <p className="text-sm text-ink">{message}</p>

      {hasServerShops && shops && (
        <NearbyShopsView
          inputId={inputId}
          postcode={shops.postcode}
          onPostcodeChange={() => {}}
          onSearch={() => {}}
          phase="done"
          result={shops}
          error={null}
        />
      )}

      {/* Always offer a live lookup near any postcode (static help stays too). */}
      <NearbyShops category={category} />
    </section>
  );
}
