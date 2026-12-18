---
inclusion: fileMatch
fileMatchPattern: ["apps/web/**"]
---

# FixFirst - UI guidelines

- Mobile-first PWA; every flow must be usable at 390px width and keyboard/screen-reader accessible.
- Verdicts shown with colour plus text and icon (never colour alone): Safe to try / Check before proceeding / Do not DIY, with consistent tokens per verdict.
- Guided capture UX: photo checklist (angle, lighting, label), audio consent screen with visible recording state, quality feedback before upload.
- Ranked diagnosis list with confidence displayed as words + percentage, cited evidence chips linking to the captured photo/audio segment and knowledge-base source.
- Loading, empty, error, offline and "model can't tell" states designed for every screen; skeleton loaders over spinners on slow pipelines.
- Demo mode: seeded technicians visibly labelled FAKE/DEMO; no dark patterns; consent copy plain-language.
- Interactive explanations: annotated overlay, exploded diagram, and three.js viewer must degrade gracefully (static fallback image) on low-end devices.
