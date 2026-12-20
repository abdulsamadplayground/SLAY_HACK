---
name: audio-feasibility-test
description: Run candidate audio tagging models (YAMNet, PANNs, AST, CLAP) over a folder of labelled fault-sound clips and compare label separation to decide whether audio stays in the FixFirst pipeline. Use when testing audio model feasibility, comparing audio taggers, or deciding to drop audio from the pipeline.
---

# audio-feasibility-test

1. Point the harness at a clip folder (`eval/data/audio/`) with per-fault-class subfolders (e.g. drum_bearing, motor_hum, rattle, water_flow, drill_gear_noise).
2. For each candidate model: extract tag/embedding scores, compute per-class separation (mean pairwise distance between classes vs within class, or linear-probe accuracy on the embeddings), and per-class top-tag stability.
3. Record per model: name, revision, licence (ATTRIBUTIONS.md), runtime per clip on this machine, and separation metrics into `eval/results/audio-feasibility.md`.
4. Decision rule: keep audio in the pipeline only if at least one open-licence model separates the target classes clearly better than chance with stable labels; otherwise recommend photo + questions as core and audio as optional enrichment.
5. Write the recommendation as a one-paragraph ADR in `docs/decisions.md`.
