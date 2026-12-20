# FixFirst - working agreement

Invoke with `#workflow` when starting a session or feature.

1. **Source of truth is `FixFirst_Development_Brief.md` v2.0.** If a spec or steering file conflicts with it, the brief wins and the conflict is flagged. Spec order and scope are in brief §18 (S0–S12); build in order, keep each spec small and shippable, Must items first.
2. **Never invent data or metrics.** Every number shown to users, in the README or in submission text must be computed by code from real data or an eval run.
3. **Gates:** Gate 1 (data viability, brief §8.4) gates all predictive claims — if it fails, fall back to Plan A (retrieval-only, no predictive claims). Gate 2 (brief §19) = end-to-end report works locally on ≥ 5 cases before building Should-tier work.
4. **Cut lines (apply in order if behind):** 3D model → CLAP audio → label OCR → technician/admin demo → OSM listings → photo overlay → clarifying loop. **Never cut:** safety gate, evaluation, template fallback, attribution, deployed demo, submission assets.
5. **Small commits**, conventional messages (`feat:`, `fix:`, `safety:`, `docs:`, `eval:`, `chore:`). Safety-logic changes use `safety:` and must include tests.
6. **ATTRIBUTIONS.md** updated whenever a model/dataset/3D asset is adopted (licence-check skill). Record licence decisions.
7. Refresh README setup steps and append one-paragraph ADRs to `docs/decisions.md` after meaningful changes.
8. Before any submission-ready state: run `make lint`, `make test`, `make eval`, `scripts/pre-commit.sh`; verify all external links logged-out.
9. Ask before: global installs, paid services, API keys, adding a non-open-licence dependency, or sending project data to a third party.
