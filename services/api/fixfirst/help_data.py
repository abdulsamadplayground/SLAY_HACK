"""Real-world help (S9): data-driven community-repair and support links.

Static and offline — no network lookups. OSM/local listings are a later Should
(brief §18). Every entry is a stable, general resource; per-category entries add
a manufacturer-support pointer. Returned as structured links so the UI can
render name + url + kind.
"""

from __future__ import annotations

from fixfirst.schema import HelpResource

# Links shown for every category (community repair first — the differentiator).
_COMMON: list[HelpResource] = [
    HelpResource(
        name="Find a Repair Café near you",
        url="https://www.repaircafe.org/en/visit/",
        kind="community",
        note="Free, volunteer-run events where you can get hands-on help fixing it.",
    ),
    HelpResource(
        name="The Restart Project",
        url="https://therestartproject.org/",
        kind="community",
        note="Community repair events and guides (UK-based, worldwide directory).",
    ),
    HelpResource(
        name="iFixit repair guides",
        url="https://www.ifixit.com/",
        kind="guide",
        note="Step-by-step teardown and repair guides with parts and tools.",
    ),
]

# Per-category additions (e.g. where manufacturer support typically lives).
_BY_CATEGORY: dict[str, list[HelpResource]] = {
    "vacuum_cleaner": [
        HelpResource(
            name="Manufacturer spares & support",
            url="https://www.manualslib.com/",
            kind="manufacturer",
            note="Find your model's manual, filters and spare parts by brand.",
        ),
    ],
    "power_tool": [
        HelpResource(
            name="Manufacturer spares & service centres",
            url="https://www.manualslib.com/",
            kind="manufacturer",
            note="Look up your tool's manual and authorised service options.",
        ),
    ],
    "small_kitchen_appliance": [
        HelpResource(
            name="Manufacturer spares & support",
            url="https://www.manualslib.com/",
            kind="manufacturer",
            note="Find your appliance's manual, seals and spare parts by brand.",
        ),
    ],
}


def get_help(category: str) -> list[HelpResource]:
    """Return the help links for a category (common links + any specifics)."""
    specific = _BY_CATEGORY.get(category, [])
    # Community/guide links first, then manufacturer support.
    return [*_COMMON, *specific]
