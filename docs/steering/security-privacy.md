# FixFirst - security and privacy steering

> Kept in sync with `FixFirst_Development_Brief.md` v2.0 §15.

## Privacy

- Consent checkboxes before upload: (a) store media temporarily, (b) allow analysis by a configured external model (only if one is used). Explain that audio may capture background voices.
- Strip EXIF/geolocation from every image at ingest; store audio without original filename metadata.
- Retention: delete raw media after 24 h or on session end unless the user saves the case. In demo mode use no real people's media.
- No real names, emails or addresses required for the public demo.
- Round coordinates to ~1 km before sending anywhere; coarse location only.
- Scrub emails/phone numbers from ORA problem text with regex before storing or displaying.
- Free hosted LLM tiers may use submitted data (VERIFY per provider). **Default for the public demo is text-only to hosted providers;** never send photos/audio to such providers without explicit consent.

## Security

- Secrets only via environment variables (`.env`, gitignored; see `.env.example`). Never in code, configs, steering, hooks, logs or commits. Pre-commit runs a secrets scan.
- Server-side keys only. Rate limiting on all endpoints. File size/type/count limits (photos ≤ 3, ≤ 5 MB each, JPEG/PNG; audio ≤ 30 s, ≤ 10 MB). MIME + magic-byte validation; reject anything else with a clear error.
- Validate and sanitise all inputs (Pydantic at every boundary). The LLM has no tool use. Output is schema-validated.
- Parameterised SQLite queries. Hash passwords for demo accounts. Role checks on technician/admin routes, with tests.
- Request ids in logs; no stack traces to clients; structured logs carry no personal data.
- Seeded technician/admin records are visibly marked as demo/fake in every response and UI surface.

## Licensing

- Maintain `ATTRIBUTIONS.md`: ORA (CC BY-SA 4.0), OpenStreetMap (ODbL), every model + licence, every significant library, every 3D asset / sample audio.
- Derived artefacts (cleaned subset, embeddings, trained model) are adaptations of CC BY-SA data: publish only with attribution under the same licence; keep raw data out of the repo. App code may carry its own licence (VERIFY; not legal advice).
- ESC-50 or other audio used for testing is CC BY-NC with per-clip licences — acceptable for non-commercial test use only, and must be recorded.
