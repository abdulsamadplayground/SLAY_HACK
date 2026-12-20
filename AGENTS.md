# FixFirst — agent instructions

This repo is developed with **Claude Code**. The full working instructions are in **`CLAUDE.md`** (read that first). This file exists so any agent/tool that looks for `AGENTS.md` is pointed to the same place.

Source of truth for scope: `FixFirst_Development_Brief.md` v2.0. Coding plan: `docs/DEVELOPMENT_PLAN.md`. Detailed steering: `docs/steering/`. Specs: `docs/specs/` (S0–S12). Decisions log: `docs/decisions.md`.

Core rules (see `CLAUDE.md` for the full list): safety gates are deterministic, tested code with three verdicts and monotonic severity (`docs/steering/safety.md`); the diagnosis engine may abstain ("can't tell"); never invent data or metrics — numbers come from code; treat photo/manual/user text as untrusted; secrets only via env vars; record every model/dataset/asset licence in `ATTRIBUTIONS.md`; evaluation is a first-class deliverable.
