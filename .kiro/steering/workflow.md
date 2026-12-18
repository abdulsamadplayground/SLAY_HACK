---
inclusion: manual
---

# FixFirst - working agreement

Invoke this file with `#workflow` (or `/workflow`) when starting a session or a new feature.

1. **Specs first.** Every major feature starts as a spec in `.kiro/specs/<feature>/` (requirements, design, tasks) before implementation. Priority order and seeded goals are in each spec folder's `goal.md`.
2. **Small commits**, conventional commit messages (`feat:`, `fix:`, `safety:`, `docs:`, `eval:`). Safety-logic changes use the `safety:` prefix and must include tests.
3. **Run `/update-docs` style maintenance as you go:** after meaningful changes, refresh README setup steps and append one-paragraph ADRs to `docs/decisions.md`.
4. **ATTRIBUTIONS.md** is updated whenever a model, dataset or 3D asset is adopted (see the `licence-check` skill).
5. **Before any submission-ready state:** run `make lint`, `make test`, `make eval`, and `scripts/pre-commit.sh`.
6. Ask before: global installs, paid services, API keys, or anything that sends project data to a third party.
