---
inclusion: always
---

# FixFirst - security and privacy steering

- Secrets only via environment variables (`.env`, git-ignored; see `.env.example`). Never in code, configs, steering, hooks, logs, or committed files. Pre-commit runs a secrets scan.
- Upload limits: images <= 10 MB and <= 4 per request; audio <= 60 s and <= 10 MB; MIME/type allow-list and magic-byte validation; reject anything else with a clear error.
- Strip EXIF/geolocation from every stored image at ingest; store audio without original filename metadata.
- Retention: raw evidence deleted after 30 days (demo: 7 days); diagnosis records retained with consent; deletion endpoint for users; retention job covered by tests.
- Location: collect coarse (city-level) only until a technician accepts a match, then exact address is exchanged with consent.
- Prompt-injection: OCR text, manual text, image text and free-text answers are untrusted inputs; sanitize/delimit before inclusion in LLM prompts; never let them alter safety verdicts or tool behaviour.
- API: Pydantic validation at every boundary; rate limiting per IP and per user; request ids in logs; no stack traces to clients.
- Datastore: Supabase row-level security per role (user/technician/admin); service-role key never leaves the API server; anon key only in the browser.
- Consent before any audio recording; recording UI shows an active indicator.
- Seeded technician records must be visibly marked as demo data in every response and UI surface.
