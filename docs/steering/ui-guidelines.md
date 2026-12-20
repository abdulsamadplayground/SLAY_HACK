# FixFirst - UI guidelines

> Kept in sync with `FixFirst_Development_Brief.md` v2.0 §6, §12, §17.

- Mobile-first PWA; every flow usable at **360 px** width; keyboard-navigable and screen-reader accessible; touch targets ≥ 44 px; contrast meets WCAG AA.
- Intake: category selection, guided text prompts (placeholder guidance), up to 3 photo uploads, audio record (MediaRecorder) or upload (≤ 30 s), consent controls. Audio consent screen shows a visible recording state.
- **Report order:** verdict first, then outcome odds **with sample size**, candidate causes with citations to similar cases, interactive Evidence Explorer, safe next steps, real-help options, limitations, attribution.
- Verdicts shown with colour **plus** text **plus** icon (never colour alone): `SAFE_TO_TRY` / `CHECK_FIRST` / `DO_NOT_DIY`, consistent tokens per verdict. A `DO_NOT_DIY` fire/smoke case shows an emergency message first and no DIY steps.
- **Evidence Explorer (Must):** outcome bars for similar cases (with n), barrier breakdown for end-of-life cases, similar-case cards with source citation, filters by country/year, a "what we noticed" panel. All numbers come from the report's stats object, matching the report JSON exactly.
- Photo/audio output is labelled **unverified** ("what we noticed" / "what we heard"). Annotated photo overlay (Should) and the one 3D model (Could) carry disclaimers and degrade to static fallbacks.
- Every screen designs loading, empty, error, offline, and abstain ("can't tell") states; skeleton loaders over spinners on slow pipelines.
- Demo mode: seeded technicians visibly labelled FAKE/DEMO; plain-language consent; no dark patterns.
