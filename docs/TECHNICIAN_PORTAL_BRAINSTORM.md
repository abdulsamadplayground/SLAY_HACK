# FixFirst — technician portal / "real help" brainstorm

> Status date: 2026-12-21. Exploratory. The brief (§"real help") deliberately
> scopes help as **repair-café links + OSM listings + a diagnosis passport + a
> thin, clearly-labelled technician demo** — *not* a live marketplace. This doc
> keeps that MVP honest while sketching the fuller vision so the hackathon slice
> is a credible first step, not a toy.

## The problem to solve

FixFirst already does the hard part: it tells a person *what is likely wrong*,
*how likely a fix is*, *whether it's safe to try*, and *safe steps*. The project's
promise is "the user gets **actual help**" — but right now the trail ends at
static links. The gap: a person who **can't or shouldn't** DIY (a `DO_NOT_DIY`
case, or someone who just doesn't want to) has nowhere structured to go. Research
backs this up — many consumers simply don't know where to take something for
repair. The opportunity is to **bridge diagnosis → a human who can fix it**, and
to do it with the one asset FixFirst already produces: a rich, structured
**diagnosis passport**.

## How others do it (prior art)

- **Swappa Repair Network** — a free directory of vetted repair shops; shops must
  show verifiable business details and offer a **30-day minimum warranty**.
  Lesson: *credential verification + a warranty floor* build trust cheaply.
- **Nimble** — logistics model: a request fans out to local experts; the item is
  picked up, repaired, returned. Lesson: *request-routing + fulfilment* is the
  heavyweight version.
- **iFixit × RepairDesk** — routes a repair request to a local shop's POS.
  Lesson: *integrate with where technicians already work* rather than building a
  new CRM.
- **Fixit Clinic / Repair Café / The Restart Project / ORA Community Repair Hub** —
  volunteer-run community events where things get fixed *with* the owner.
  Lesson: a *community-event layer* fits FixFirst's ethos and is already open-data.

Two distinct models emerge: a **directory** (list + match) and a **marketplace/
routing** service (quotes, pickup, fulfilment). FixFirst should start as a
directory with a structured handoff, and only grow toward routing.

## The key insight: the diagnosis passport IS the handoff

A technician's first 10 minutes are triage. FixFirst can hand that over for free.
The passport already contains everything a tech needs to quote without a phone
call: category, symptom text, the **calibrated outcome odds**, the **similar real
repair cases** (often with the actual fix and the parts used), the safety verdict,
and the **unverified** photo/audio findings. That's a far better intake than "my
vacuum is broken." The portal is, at its core, **"send my passport to someone who
can help."**

## A phased proposal (MVP → ambitious)

### Phase 0 — MVP demo (fits the brief, demoable now)
- **Richer real-help layer**: keep the Repair Café / Restart / iFixit links, add
  **OSM-based local listings** (repair shops near a postcode) and the **ORA
  Community Repair Hub** event directory (open data, on-ethos).
- **"Send to a technician" from the passport**: a button that packages the
  passport (JSON + printable view) as a handoff. In the demo it posts to a
  **seeded, clearly `FAKE/DEMO`-labelled technician inbox** (the brief's thin
  technician demo) — no real accounts, no PII, no dark patterns.
- **Routing rule**: `DO_NOT_DIY` and `CHECK_FIRST` cases surface the technician
  hand-off *first*; `SAFE_TO_TRY` leads with self-repair and offers help as a
  fallback. This directly operationalises "the user gets actual help" and ties it
  to the safety gate.

### Phase 1 — Real directory (post-hackathon, still light)
- A vetted **shop directory** (Swappa-style): verifiable business details, a
  warranty floor, category/speciality tags, distance from the user. Seeded from
  OSM + partner lists; shops claim their listing.
- **Filter by what FixFirst knows**: show shops that handle *this category* and,
  ideally, this failure mode — using the predicted outcome to set expectations
  ("most shops fixed this; typical barrier was parts availability").

### Phase 2 — Two-sided portal (technician accounts)
- **Technician view**: an inbox of incoming passports, each a structured triage;
  the tech can accept, request more info (one bounded question), or decline with a
  reason. A lightweight reputation/warranty record.
- **User view**: track a request, compare responses, choose. No payments held by
  FixFirst (hand off to the shop) — avoids becoming a money transmitter.

### Phase 3 — Routing / fulfilment (the Nimble end)
- Optional pickup-and-return logistics, quotes, scheduling. Heavyweight; only if
  there's real demand. Likely a partner integration, not built in-house.

## Design & safety guardrails (apply from Phase 0)

- **Privacy first**: a passport shared externally must be *user-initiated* and
  *minimised* — no account required, location only as coarse as needed (postcode,
  not GPS), photos already EXIF-stripped, explicit consent per share. Nothing
  auto-sent.
- **Trust signals**: verified credentials + a warranty floor (Swappa's lesson),
  shown plainly; demo technicians always labelled FAKE.
- **The safety gate still governs**: a `DO_NOT_DIY` passport must carry the
  escalation context and *no* DIY steps to the technician view too; the portal
  never lets a tech-side message relax the verdict shown to the user.
- **No lock-in / no dark patterns**: community (free) options are shown alongside
  paid shops, never buried. FixFirst stays guidance, not a sales funnel.
- **Don't reinvent CRMs**: integrate with where technicians already are (POS like
  RepairDesk, existing directories) rather than building scheduling from scratch.

## Recommended hackathon slice

Build **Phase 0**: the enriched help layer (OSM + Community Repair Hub events) and
a **"send my diagnosis passport to a technician"** flow into a seeded, FAKE-labelled
technician inbox, with routing driven by the safety verdict. It is demoable,
on-brief, privacy-clean, and tells a complete story — *diagnose → decide → get
real help* — while the passport-as-handoff is the defensible, novel core that the
fuller marketplace would later build on.

## Validated implementation decisions (research 2026-12-22)

Three delivery options were weighed (web research, 2026-12-22). The verdict
sharpens Phase 0 into concrete, on-ethos tech choices:

- **"Real people" without building a labour pool.** A two-sided marketplace is
  infeasible solo in the hackathon window (cold-start on the supply side). The
  real-people network *already exists and is open*: **Repair Café** (4,000+ groups)
  and **The Restart Project's Community Repair Hub** (events exposed via an API,
  open-source "Restarters spec", also used by iFixit). Route to existing community
  repair events; don't recruit technicians. Bonus: these communities are the *same
  source* that generates the ORA dataset we retrieve from — routing back to them
  closes the loop authentically.
- **Local shops: use OpenStreetMap, not Google.** Google Places costs ~$32/1k
  calls after a 5k free cap, needs a billing-enabled key, and cuts against our
  open-data ethos and the brief's "ask before paid services / new API keys" rule.
  The open equivalent is **free, keyless, ODbL-licensed** and already in the plan:
  - **Geocode** the user's postcode with **Nominatim** (`nominatim.openstreetmap.org`).
    Honour its [usage policy](https://operations.osmfoundation.org/policies/nominatim/):
    a custom `User-Agent`, **no client-side autocomplete, no bulk/periodic calls**,
    geocode **once per report server-side, and cache** the result.
  - **Nearby shops** via the **Overpass API** over OSM tags:
    `craft=electronics_repair`, `shop=appliance`/`vacuum_cleaner`/`hardware`,
    `craft=electrician`. Example:
    ```
    [out:json][timeout:25];
    nwr["craft"="electronics_repair"](around:5000,{lat},{lon});
    out center 20;
    ```
    Cache by (postcode, category); set a short timeout and fall back to the static
    links if Overpass is slow or down.
- **Mock technician portal = labelled demo only.** Keep Phase 0's seeded
  `FAKE/DEMO` inbox strictly as a sandbox for the submission story; never present
  it as real humans accepting requests (CLAUDE.md: never fabricate records).

**Architecture:** the live lookup is a **separate, additive endpoint**
(`GET /api/nearby?postcode=&category=`), *not* part of the deterministic pipeline —
so the core diagnosis stays offline/template-safe and the report degrades to static
links when the network or Overpass is unavailable. The web report calls it lazily
once the user types a postcode (coarse location only, no GPS, no account).

**Success criterion (what we test):** a real postcode search returns **real OSM
repair shops** (name + distance + address), rendered in the report, with static
links still shown as fallback. Attribution for OSM (ODbL) recorded in
`ATTRIBUTIONS.md`.

---

### Sources
- Open repair networks: [iFixit × Repair Café](https://www.ifixit.com/News/66508/ifixit-and-repair-cafe-join-forces),
  [Community Repair Hub (events via API)](https://www.ifixit.com/News/117940/community-repair-hub-launch),
  [Restarters API](https://talk.restarters.net/t/calendar-api/38380),
  [TheRestartProject on GitHub](https://github.com/TheRestartProject/).
- Maps/data: [OSM `craft=electronics_repair`](https://wiki.openstreetmap.org/wiki/Tag:craft%3Delectronics_repair),
  [Nominatim usage policy](https://operations.osmfoundation.org/policies/nominatim/),
  [Google Maps pricing](https://developers.google.com/maps/billing-and-pricing/pricing) (rejected: paid/keyed).
- Marketplace comparators: [ClickMechanic](https://www.clickmechanic.com/how-it-works),
  [WhoCanFixMyCar](https://active.partners/company-profile/WhoCanFixMyCar.com).
- Swappa Repair Network — directory, warranty floor, verifiable credentials.
- Nimble — pickup/return repair logistics (Fast Company).
- iFixit Pro / RepairDesk routing; iFixit guidance on finding a local shop; Fixit
  Clinic / Repair Café / Restart Project community events.
- Open Repair Alliance / Restart Project Community Repair Hub (open event data).
- Consumer Reports & repair.org — right-to-repair context; many consumers don't
  know where to get repairs.
