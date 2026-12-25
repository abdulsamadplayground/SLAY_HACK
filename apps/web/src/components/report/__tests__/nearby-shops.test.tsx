import { describe, it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { NearbyShopsView } from "../NearbyShops.tsx";
import type { NearbyResult } from "../../../types/report.ts";

const noop = () => {};

const okResult: NearbyResult = {
  postcode: "SW1A 1AA",
  category: "vacuum_cleaner",
  shops: [
    {
      name: "Near Appliances",
      kind: "Appliance shop",
      distance_km: 0.4,
      address: "10 High St, London",
      osm_url: "https://www.openstreetmap.org/way/2",
      lat: 51.5,
      lon: -0.12,
    },
  ],
  source: "openstreetmap",
  attribution: "Shop data © OpenStreetMap contributors, ODbL.",
  status: "ok",
};

function render(props: Partial<Parameters<typeof NearbyShopsView>[0]>) {
  return renderToStaticMarkup(
    <NearbyShopsView
      inputId="pc"
      postcode=""
      onPostcodeChange={noop}
      onSearch={noop}
      phase="idle"
      result={null}
      error={null}
      {...props}
    />,
  );
}

describe("NearbyShopsView", () => {
  it("always renders a labelled, keyboard-usable postcode input + search", () => {
    const html = render({});
    expect(html).toContain("Find repair shops near you");
    expect(html).toContain('for="pc"'); // label is tied to the input
    expect(html).toContain('id="pc"');
    expect(html).toContain("Search");
    // coarse-location promise is stated plainly
    expect(html).toContain("no account");
  });

  it("renders results (name, distance, address, OSM link) from a lookup", () => {
    const html = render({ phase: "done", result: okResult });
    expect(html).toContain("Near Appliances");
    expect(html).toContain("0.4 km away");
    expect(html).toContain("10 High St, London");
    expect(html).toContain("https://www.openstreetmap.org/way/2");
    expect(html).toContain("OpenStreetMap contributors"); // attribution shown
  });

  it("includes the map container when a result has shop coordinates", () => {
    const html = render({ phase: "done", result: okResult });
    // Map is Leaflet-driven and client-only; in SSR its container renders but
    // empty. The list stays the accessible primary representation.
    expect(html).toContain("Map of nearby repair shops");
    expect(html).toContain("Near Appliances"); // list still present alongside
  });

  it("omits the map when no shop has usable coordinates", () => {
    const html = render({
      phase: "done",
      result: {
        ...okResult,
        shops: [
          {
            ...okResult.shops[0],
            lat: Number.NaN,
            lon: Number.NaN,
          },
        ],
      },
    });
    expect(html).not.toContain("Map of nearby repair shops");
    expect(html).toContain("Near Appliances"); // list still renders
  });

  it("shows the empty-state message for no_results", () => {
    const html = render({
      phase: "done",
      result: {
        ...okResult,
        shops: [],
        status: "no_results",
        note: "No listed repair shops found near that postcode — try a nearby town or city.",
      },
    });
    expect(html).toContain("try a nearby town or city");
    expect(html).not.toContain("openstreetmap.org/way/2");
  });

  it("shows the geocode_failed note", () => {
    const html = render({
      phase: "done",
      result: {
        ...okResult,
        shops: [],
        status: "geocode_failed",
        note: "We couldn't find that postcode. Check it, or try a nearby town or city.",
      },
    });
    expect(html).toContain("find that postcode");
  });

  it("shows an error state and keeps the static links as fallback", () => {
    const html = render({ phase: "error", error: "The map service is busy." });
    expect(html).toContain("The map service is busy.");
    expect(html).toContain("links above still work");
  });

  it("indicates loading while searching", () => {
    const html = render({ phase: "loading" });
    expect(html).toContain("Searching OpenStreetMap…");
  });
});
