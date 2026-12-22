"""Tests for the live OSM "repair shops near me" lookup (fixfirst.nearby).

No live network: the single HTTP seam (``nearby._get_json``) is monkeypatched.
Covers tag mapping, haversine, Overpass parsing/sorting, and every graceful
failure path (bad postcode, geocode miss, timeouts, non-200, empty results),
plus caching and the GET /api/nearby route.
"""

from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient
from fixfirst import nearby
from fixfirst.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def _clear_caches():
    nearby._reset_caches()
    yield
    nearby._reset_caches()


# --- category -> OSM tags ----------------------------------------------------
def test_tags_for_known_categories() -> None:
    assert ("craft", "electronics_repair") in nearby.tags_for_category("vacuum_cleaner")
    assert ("shop", "vacuum_cleaner") in nearby.tags_for_category("vacuum_cleaner")
    assert ("shop", "hardware") in nearby.tags_for_category("power_tool")
    assert ("shop", "appliance") in nearby.tags_for_category("small_kitchen_appliance")


def test_tags_for_unknown_category_falls_back_to_defaults() -> None:
    assert nearby.tags_for_category("spaceship") == nearby._DEFAULT_TAGS


# --- haversine ---------------------------------------------------------------
def test_haversine_known_distance() -> None:
    # London (approx) to Paris (approx) ~ 343 km.
    d = nearby.haversine_km(51.5074, -0.1278, 48.8566, 2.3522)
    assert 330 < d < 360


def test_haversine_zero_for_same_point() -> None:
    assert nearby.haversine_km(51.5, -0.1, 51.5, -0.1) == pytest.approx(0.0, abs=1e-9)


# --- Overpass parsing --------------------------------------------------------
def _overpass_payload() -> dict:
    return {
        "elements": [
            {
                "type": "node",
                "id": 1,
                "lat": 51.5010,
                "lon": -0.1420,
                "tags": {"name": "Far Fixers", "craft": "electronics_repair"},
            },
            {
                "type": "way",
                "id": 2,
                "center": {"lat": 51.5074, "lon": -0.1278},
                "tags": {
                    "name": "Near Appliances",
                    "shop": "appliance",
                    "addr:housenumber": "10",
                    "addr:street": "High St",
                    "addr:city": "London",
                    "addr:postcode": "SW1A 1AA",
                },
            },
            # unnamed -> dropped
            {"type": "node", "id": 3, "lat": 51.50, "lon": -0.12, "tags": {"shop": "appliance"}},
            # no coords -> dropped
            {"type": "node", "id": 4, "tags": {"name": "Ghost Shop"}},
        ]
    }


def test_parse_overpass_sorts_by_distance_and_builds_fields() -> None:
    origin = (51.5074, -0.1278)
    shops = nearby.parse_overpass(_overpass_payload(), origin)
    assert [s.name for s in shops] == ["Near Appliances", "Far Fixers"]
    near = shops[0]
    assert near.distance_km == pytest.approx(0.0, abs=0.01)
    assert near.kind == "Appliance shop"
    assert near.address == "10 High St, London, SW1A 1AA"
    assert near.osm_url == "https://www.openstreetmap.org/way/2"
    far = shops[1]
    assert far.kind == "Electronics repair"
    assert far.osm_url == "https://www.openstreetmap.org/node/1"
    assert far.distance_km > near.distance_km


def test_parse_overpass_drops_unnamed_and_coordless() -> None:
    shops = nearby.parse_overpass(_overpass_payload(), (51.5074, -0.1278))
    names = {s.name for s in shops}
    assert "Ghost Shop" not in names  # no coords
    assert len(shops) == 2  # the unnamed node is also dropped


def test_parse_overpass_caps_results() -> None:
    elements = [
        {"type": "node", "id": i, "lat": 51.0 + i / 1000, "lon": -0.1, "tags": {"name": f"S{i}"}}
        for i in range(50)
    ]
    shops = nearby.parse_overpass({"elements": elements}, (51.0, -0.1))
    assert len(shops) == nearby._MAX_SHOPS


def test_parse_overpass_dedups_repeated_elements() -> None:
    el = {"type": "node", "id": 7, "lat": 51.5, "lon": -0.1, "tags": {"name": "Dup"}}
    shops = nearby.parse_overpass({"elements": [el, el]}, (51.5, -0.1))
    assert len(shops) == 1


def test_build_overpass_query_contains_tags_and_radius() -> None:
    q = nearby.build_overpass_query(51.5, -0.1, "vacuum_cleaner")
    assert "[out:json]" in q
    assert 'nwr["craft"="electronics_repair"](around:5000,51.5,-0.1);' in q
    assert "out center" in q


# --- find_nearby_shops: graceful paths (HTTP seam monkeypatched) -------------
def _patch(monkeypatch, geocode=None, overpass=None):
    """Install a fake _get_json that routes by URL to geocode/overpass handlers.

    Each handler is either a value to return or a callable(exc-raiser).
    """

    def fake(url, *, params=None, data=None):
        if "nominatim" in url:
            if callable(geocode):
                return geocode()
            return geocode
        if callable(overpass):
            return overpass()
        return overpass

    monkeypatch.setattr(nearby, "_get_json", fake)


def test_empty_postcode_is_geocode_failed_without_network(monkeypatch) -> None:
    def boom(url, **kw):
        raise AssertionError("no network call should happen for empty postcode")

    monkeypatch.setattr(nearby, "_get_json", boom)
    res = nearby.find_nearby_shops("   ", "vacuum_cleaner")
    assert res.status == "geocode_failed"
    assert res.shops == []
    assert res.source == "openstreetmap"


def test_geocode_miss_returns_geocode_failed(monkeypatch) -> None:
    _patch(monkeypatch, geocode=[])  # Nominatim found nothing
    res = nearby.find_nearby_shops("ZZ99 9ZZ", "vacuum_cleaner")
    assert res.status == "geocode_failed"
    assert res.shops == []


def test_geocode_timeout_returns_geocode_failed(monkeypatch) -> None:
    def timeout():
        raise httpx.TimeoutException("slow")

    _patch(monkeypatch, geocode=timeout)
    res = nearby.find_nearby_shops("SW1A 1AA", "vacuum_cleaner")
    assert res.status == "geocode_failed"


def test_overpass_timeout_returns_lookup_failed(monkeypatch) -> None:
    def timeout():
        raise httpx.TimeoutException("slow")

    _patch(monkeypatch, geocode=[{"lat": "51.5", "lon": "-0.1"}], overpass=timeout)
    res = nearby.find_nearby_shops("SW1A 1AA", "vacuum_cleaner")
    assert res.status == "lookup_failed"
    assert res.shops == []


def test_overpass_non_200_returns_lookup_failed(monkeypatch) -> None:
    def http_error():
        req = httpx.Request("POST", nearby._OVERPASS_URL)
        resp = httpx.Response(503, request=req)
        raise httpx.HTTPStatusError("busy", request=req, response=resp)

    _patch(monkeypatch, geocode=[{"lat": "51.5", "lon": "-0.1"}], overpass=http_error)
    res = nearby.find_nearby_shops("SW1A 1AA", "vacuum_cleaner")
    assert res.status == "lookup_failed"


def test_overpass_empty_returns_no_results(monkeypatch) -> None:
    _patch(monkeypatch, geocode=[{"lat": "51.5", "lon": "-0.1"}], overpass={"elements": []})
    res = nearby.find_nearby_shops("SW1A 1AA", "vacuum_cleaner")
    assert res.status == "no_results"
    assert res.shops == []
    assert res.note


def test_success_returns_sorted_ok(monkeypatch) -> None:
    _patch(
        monkeypatch,
        geocode=[{"lat": "51.5074", "lon": "-0.1278"}],
        overpass=_overpass_payload(),
    )
    res = nearby.find_nearby_shops("SW1A 1AA", "vacuum_cleaner")
    assert res.status == "ok"
    assert [s.name for s in res.shops] == ["Near Appliances", "Far Fixers"]
    assert res.postcode == "SW1A 1AA"
    assert "OpenStreetMap" in res.attribution


def test_results_are_cached(monkeypatch) -> None:
    calls = {"n": 0}

    def fake(url, *, params=None, data=None):
        calls["n"] += 1
        if "nominatim" in url:
            return [{"lat": "51.5074", "lon": "-0.1278"}]
        return _overpass_payload()

    monkeypatch.setattr(nearby, "_get_json", fake)
    nearby.find_nearby_shops("SW1A 1AA", "vacuum_cleaner")
    first = calls["n"]
    nearby.find_nearby_shops("SW1A 1AA", "vacuum_cleaner")  # served from cache
    assert calls["n"] == first  # no further network calls


# --- route -------------------------------------------------------------------
def test_route_empty_postcode_is_200_geocode_failed() -> None:
    resp = client.get("/api/nearby", params={"postcode": "", "category": "vacuum_cleaner"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "geocode_failed"
    assert body["shops"] == []
    assert body["source"] == "openstreetmap"


def test_route_returns_shops(monkeypatch) -> None:
    def fake(url, *, params=None, data=None):
        if "nominatim" in url:
            return [{"lat": "51.5074", "lon": "-0.1278"}]
        return _overpass_payload()

    monkeypatch.setattr(nearby, "_get_json", fake)
    resp = client.get(
        "/api/nearby",
        params={"postcode": "SW1A 1AA", "category": "small_kitchen_appliance"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["shops"][0]["name"] == "Near Appliances"
