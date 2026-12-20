---
name: licence-check
description: Record a model, dataset, or 3D asset's licence and source in ATTRIBUTIONS.md and flag licences incompatible with FixFirst's open/demo requirements. Use when adopting any model, dataset, glTF asset, font, or library whose licence needs checking.
---

# licence-check

1. Identify the exact artefact: model/dataset/asset name, version or git revision, and canonical source URL (Hugging Face model card, dataset page, or asset repo).
2. Read the licence from the primary source, not a secondary listing. Note licence text file copies under `LICENSES/` where redistribution requires it.
3. Append a row to ATTRIBUTIONS.md: name, version/revision, source URL, licence, how used in FixFirst.
4. Flag as INCOMPATIBLE anything non-commercial, research-only, or share-alike-incompatible with our distribution plan (public demo + open repo); surface the conflict to the user before adoption instead of deciding silently.
5. If replacing a previously listed artefact, keep the old row with a "replaced by" note rather than deleting history.
