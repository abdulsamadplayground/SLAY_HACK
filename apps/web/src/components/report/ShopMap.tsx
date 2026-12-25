import { useEffect, useRef } from "react";
import type { NearbyShop } from "../../types/report.ts";

/**
 * Supplementary Leaflet map for the nearby-shop results. It is additive: the
 * accessible shop list in NearbyShops stays the primary representation, and the
 * whole report works with this map absent. Leaflet is loaded with a dynamic
 * import so it never enters the initial bundle and never runs during SSR (the
 * view test renders `NearbyShopsView` to static markup, where this effect does
 * not fire). OSM tiles carry the ODbL "© OpenStreetMap contributors" credit
 * required by the tile usage policy; see ATTRIBUTIONS.md.
 */
export default function ShopMap({ shops }: { shops: NearbyShop[] }) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    const points = shops.filter(
      (s) => Number.isFinite(s.lat) && Number.isFinite(s.lon),
    );
    if (!el || points.length === 0) return;

    let cancelled = false;
    // Hold the created map so cleanup can tear it down even if the async
    // import resolves after the component unmounts.
    let map: import("leaflet").Map | null = null;

    (async () => {
      const L = await import("leaflet");
      await import("leaflet/dist/leaflet.css");
      if (cancelled || !containerRef.current) return;

      map = L.map(el, {
        scrollWheelZoom: false,
        attributionControl: true,
      });

      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "© OpenStreetMap contributors",
      }).addTo(map);

      const latlngs: [number, number][] = [];
      points.forEach((s, i) => {
        const latlng: [number, number] = [s.lat, s.lon];
        latlngs.push(latlng);
        const icon = L.divIcon({
          className: "",
          html: `<span class="shop-pin">${i + 1}</span>`,
          iconSize: [24, 24],
          iconAnchor: [12, 24],
          popupAnchor: [0, -22],
        });
        const dist = `${s.distance_km.toFixed(1)} km away`;
        const safeName = escapeHtml(s.name);
        const safeMeta = escapeHtml([s.kind, dist].filter(Boolean).join(" · "));
        L.marker(latlng, { icon, title: s.name, alt: s.name })
          .addTo(map as import("leaflet").Map)
          .bindPopup(
            `<strong>${safeName}</strong><br/>${safeMeta}<br/>` +
              `<a href="${encodeURI(s.osm_url)}" target="_blank" rel="noopener noreferrer">View on OpenStreetMap ↗</a>`,
          );
      });

      if (latlngs.length === 1) {
        map.setView(latlngs[0], 15);
      } else {
        map.fitBounds(latlngs, { padding: [28, 28], maxZoom: 16 });
      }
    })();

    return () => {
      cancelled = true;
      map?.remove();
    };
  }, [shops]);

  return (
    <div
      ref={containerRef}
      role="img"
      aria-label="Map of nearby repair shops. The full list is shown below."
      className="mb-3 h-56 w-full overflow-hidden rounded-lg border border-line bg-brand-50"
    />
  );
}

/** Minimal HTML escaping for OSM-sourced text placed into popup markup.
 *  Shop names/kinds are untrusted data, so never interpolate them raw. */
function escapeHtml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}
