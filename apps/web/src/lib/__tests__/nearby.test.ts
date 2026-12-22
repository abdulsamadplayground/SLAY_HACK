import { describe, it, expect, vi, afterEach } from "vitest";
import { ApiError, fetchNearby } from "../api.ts";
import type { NearbyResult } from "../../types/report.ts";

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

afterEach(() => vi.unstubAllGlobals());

describe("fetchNearby", () => {
  it("builds the query string and returns the parsed result on success", async () => {
    const fetchMock = vi.fn(
      async (_url: string, _init?: RequestInit) =>
        new Response(JSON.stringify(okResult), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const res = await fetchNearby("SW1A 1AA", "vacuum_cleaner");
    expect(res.status).toBe("ok");
    expect(res.shops[0].name).toBe("Near Appliances");

    const url = fetchMock.mock.calls[0][0];
    expect(url).toContain("/api/nearby?");
    expect(url).toContain("postcode=SW1A+1AA");
    expect(url).toContain("category=vacuum_cleaner");
  });

  it("passes through a graceful non-ok status (HTTP 200)", async () => {
    const body: NearbyResult = { ...okResult, shops: [], status: "no_results" };
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify(body), { status: 200 })),
    );
    const res = await fetchNearby("ZZ99 9ZZ", "power_tool");
    expect(res.status).toBe("no_results");
    expect(res.shops).toHaveLength(0);
  });

  it("throws an ApiError when the API responds non-2xx", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => new Response("", { status: 500 })));
    await expect(fetchNearby("SW1A 1AA", "vacuum_cleaner")).rejects.toBeInstanceOf(
      ApiError,
    );
  });

  it("wraps a network failure (API down) as ApiError status 0", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new TypeError("network down");
      }),
    );
    await expect(fetchNearby("SW1A 1AA", "vacuum_cleaner")).rejects.toMatchObject({
      status: 0,
    });
  });
});
