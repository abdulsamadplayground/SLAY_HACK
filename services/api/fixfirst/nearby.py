"""Live "repair shops near me" lookup over OpenStreetMap (additive).

This module is **not** part of the deterministic diagnosis pipeline. It backs the
separate ``GET /api/nearby`` endpoint, which the web report calls lazily once the
user types a postcode. The core report must keep working offline / template-only
(CLAUDE.md non-negotiable #4), so every network failure here is swallowed and
returned as an empty-but-valid :class:`NearbyResult` with a non-``"ok"`` status —
this module NEVER raises out to the endpoint.

Data flow (keyless, free, open):

- **Geocode** the postcode with **Nominatim**, honouring its usage policy
  (https://operations.osmfoundation.org/policies/nominatim/): a descriptive
  ``User-Agent``, exactly **one** geocode call per request, results **cached**
  in-process by postcode. No autocomplete, no bulk/periodic calls.
- **Nearby places** via the **Overpass API** over OSM repair tags within ~5 km.
  Parsed, distance-sorted (haversine), capped, cached by ``(postcode, category)``.

Attribution (ODbL) is recorded in ``ATTRIBUTIONS.md``. All retrieved text (names,
addresses) is untrusted data and is only ever echoed back as display strings; it
never influences the diagnosis or the safety verdict.
"""

from __future__ import annotations

import logging
import math
import threading
from typing import Any

import httpx

from fixfirst.schema import NearbyResult, NearbyShop

logger = logging.getLogger("fixfirst.nearby")

# --- configuration -----------------------------------------------------------
_NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
_OVERPASS_URL = "https://overpass-api.de/api/interpreter"
# Descriptive UA per Nominatim's usage policy.
_USER_AGENT = "FixFirst/0.1 (hackathon demo; +https://openrepair.org)"
_HEADERS = {"User-Agent": _USER_AGENT, "Accept-Language": "en"}
# Short client-side timeout so the report never blocks on a slow lookup.
_TIMEOUT = 10.0
_RADIUS_M = 5000
_MAX_SHOPS = 20

# category -> list of (osm_key, osm_value) tags to search for.
_CATEGORY_TAGS: dict[str, list[tuple[str, str]]] = {
    "vacuum_cleaner": [
        ("craft", "electronics_repair"),
        ("shop", "appliance"),
        ("shop", "vacuum_cleaner"),
        ("shop", "electronics"),
    ],
    "power_tool": [
        ("craft", "electronics_repair"),
        ("shop", "hardware"),
        ("shop", "doityourself"),
        ("craft", "electrician"),
    ],
    "small_kitchen_appliance": [
        ("craft", "electronics_repair"),
        ("shop", "appliance"),
        ("shop", "electronics"),
        ("craft", "electrician"),
    ],
}
# Fallback for any unrecognised category: broad repair tags.
_DEFAULT_TAGS: list[tuple[str, str]] = [
    ("craft", "electronics_repair"),
    ("shop", "appliance"),
    ("shop", "electronics"),
]

# Human-readable labels for the tags we surface.
_KIND_LABELS: dict[tuple[str, str], str] = {
    ("craft", "electronics_repair"): "Electronics repair",
    ("craft", "electrician"): "Electrician",
    ("shop", "appliance"): "Appliance shop",
    ("shop", "vacuum_cleaner"): "Vacuum cleaner shop",
    ("shop", "electronics"): "Electronics shop",
    ("shop", "hardware"): "Hardware shop",
    ("shop", "doityourself"): "DIY / hardware store",
}

# --- in-process caches (honour Nominatim: geocode once, then cache) ----------
_lock = threading.Lock()
_geocode_cache: dict[str, tuple[float, float] | None] = {}
_result_cache: dict[tuple[str, str], NearbyResult] = {}


def _norm_postcode(postcode: str) -> str:
    """Normalise for cache keys: trim, collapse whitespace, upper-case."""
    return " ".join(postcode.split()).upper()


def tags_for_category(category: str) -> list[tuple[str, str]]:
    """Map a device category to the OSM tags to search. Unknown -> defaults."""
    return _CATEGORY_TAGS.get(category, _DEFAULT_TAGS)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometres between two lat/lon points."""
    r = 6371.0088  # mean Earth radius (km)
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def build_overpass_query(lat: float, lon: float, category: str) -> str:
    """Build the Overpass QL body for repair places within the radius."""
    clauses = "".join(
        f'nwr["{k}"="{v}"](around:{_RADIUS_M},{lat},{lon});'
        for k, v in tags_for_category(category)
    )
    return f"[out:json][timeout:25];({clauses});out center {_MAX_SHOPS + 5};"


def _address_from_tags(tags: dict[str, Any]) -> str:
    """Assemble a human-readable address from OSM addr:* tags (best-effort)."""
    house = str(tags.get("addr:housenumber", "")).strip()
    street = str(tags.get("addr:street", "")).strip()
    line1 = f"{house} {street}".strip() if street else house
    parts = [
        line1,
        str(tags.get("addr:city", "") or tags.get("addr:town", "")).strip(),
        str(tags.get("addr:postcode", "")).strip(),
    ]
    return ", ".join(p for p in parts if p)


def _kind_label(tags: dict[str, Any]) -> str:
    """Pick a human-readable label for a result from its tags."""
    for key_value, label in _KIND_LABELS.items():
        k, v = key_value
        if tags.get(k) == v:
            return label
    # Fall back to whatever craft/shop value OSM carries.
    for k in ("craft", "shop"):
        if tags.get(k):
            return str(tags[k]).replace("_", " ").capitalize()
    return "Repair place"


def parse_overpass(data: dict[str, Any], origin: tuple[float, float]) -> list[NearbyShop]:
    """Parse an Overpass JSON response into distance-sorted shops.

    Drops entries with no ``name``; uses ``center`` for ways/relations; computes
    haversine distance from ``origin``; sorts ascending; caps at ``_MAX_SHOPS``.
    """
    o_lat, o_lon = origin
    shops: list[NearbyShop] = []
    seen: set[tuple[str, Any]] = set()
    for el in data.get("elements", []):
        tags = el.get("tags") or {}
        name = str(tags.get("name", "")).strip()
        if not name:
            continue  # unnamed places are not useful to a person
        el_type = el.get("type")
        el_id = el.get("id")
        if el_type is None or el_id is None:
            continue
        key = (el_type, el_id)
        if key in seen:
            continue
        seen.add(key)
        if "lat" in el and "lon" in el:
            lat, lon = float(el["lat"]), float(el["lon"])
        elif isinstance(el.get("center"), dict):
            lat, lon = float(el["center"]["lat"]), float(el["center"]["lon"])
        else:
            continue  # no coordinates -> cannot place or measure distance
        shops.append(
            NearbyShop(
                name=name,
                kind=_kind_label(tags),
                distance_km=round(haversine_km(o_lat, o_lon, lat, lon), 2),
                address=_address_from_tags(tags),
                osm_url=f"https://www.openstreetmap.org/{el_type}/{el_id}",
                lat=lat,
                lon=lon,
            )
        )
    shops.sort(key=lambda s: s.distance_km)
    return shops[:_MAX_SHOPS]


# --- network (isolated so tests can monkeypatch a single seam) ---------------
def _get_json(url: str, *, params: dict[str, Any] | None = None, data: str | None = None) -> Any:
    """Perform ONE HTTP request and return parsed JSON. Raises on error/timeout;
    callers wrap this and translate any failure into a non-"ok" status."""
    with httpx.Client(timeout=_TIMEOUT, headers=_HEADERS) as client:
        if data is not None:
            resp = client.post(url, data=data)
        else:
            resp = client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()


def _geocode(postcode: str) -> tuple[float, float] | None:
    """Geocode a postcode via Nominatim. One call per postcode, then cached.

    Returns ``(lat, lon)`` or ``None`` (not found / failure). ``None`` is cached
    only for a clean "not found"; network failures are not cached so a later
    retry can succeed.
    """
    key = _norm_postcode(postcode)
    with _lock:
        if key in _geocode_cache:
            return _geocode_cache[key]
    try:
        data = _get_json(
            _NOMINATIM_URL,
            params={"format": "json", "q": key, "limit": "1", "addressdetails": "0"},
        )
    except Exception as exc:  # noqa: BLE001 - never raise out of the lookup
        logger.warning("nominatim geocode failed for %r: %s", key, exc)
        return None  # transient: do not cache
    if not isinstance(data, list) or not data:
        with _lock:
            _geocode_cache[key] = None  # clean "not found": cache it
        return None
    try:
        latlon = (float(data[0]["lat"]), float(data[0]["lon"]))
    except (KeyError, ValueError, TypeError):
        with _lock:
            _geocode_cache[key] = None
        return None
    with _lock:
        _geocode_cache[key] = latlon
    return latlon


def find_nearby_shops(postcode: str, category: str) -> NearbyResult:
    """Find repair shops near ``postcode`` for ``category`` via OpenStreetMap.

    Never raises: any failure returns an empty-but-valid :class:`NearbyResult`
    whose ``status`` says what went wrong.
    """
    pc_echo = postcode.strip()
    key = (_norm_postcode(postcode), category)

    # Empty / whitespace postcode: graceful geocode_failed, no network call.
    if not pc_echo:
        return NearbyResult(
            postcode=pc_echo,
            category=category,
            status="geocode_failed",
            note="Enter a postcode to find repair shops near you.",
        )

    with _lock:
        cached = _result_cache.get(key)
    if cached is not None:
        return cached

    origin = _geocode(pc_echo)
    if origin is None:
        # Not cached (transient failures can retry); only clean results are cached.
        return NearbyResult(
            postcode=pc_echo,
            category=category,
            status="geocode_failed",
            note="We couldn't find that postcode. Check it, or try a nearby town or city.",
        )

    query = build_overpass_query(origin[0], origin[1], category)
    try:
        data = _get_json(_OVERPASS_URL, data=query)
    except Exception as exc:  # noqa: BLE001 - never raise out of the lookup
        logger.warning("overpass lookup failed for %r/%r: %s", key[0], category, exc)
        return NearbyResult(
            postcode=pc_echo,
            category=category,
            status="lookup_failed",
            note="The map service is busy right now. Try again shortly, or use the links below.",
        )

    shops = parse_overpass(data if isinstance(data, dict) else {}, origin)
    if not shops:
        result = NearbyResult(
            postcode=pc_echo,
            category=category,
            status="no_results",
            note="No listed repair shops found near that postcode — try a nearby town or city.",
        )
    else:
        result = NearbyResult(
            postcode=pc_echo,
            category=category,
            shops=shops,
            status="ok",
        )
    with _lock:
        _result_cache[key] = result  # cache clean results (ok / no_results)
    return result


def _reset_caches() -> None:
    """Clear in-process caches (test helper)."""
    with _lock:
        _geocode_cache.clear()
        _result_cache.clear()
