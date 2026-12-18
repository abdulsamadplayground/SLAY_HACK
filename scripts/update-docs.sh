#!/bin/sh
# Manual "update docs" pass: refresh README setup steps and append an ADR stub
# for anything decided since the last docs/decisions.md entry.
set -e
echo "== docs refresh checklist =="
echo "1. README.md setup section: verify commands match Makefile targets."
echo "2. docs/decisions.md: add a one-paragraph ADR for any new stack/licence/pipeline decision."
echo "3. ATTRIBUTIONS.md: confirm rows exist for every model currently loaded (see ml/, services/)."
echo "4. eval/results/: regenerate metrics tables if pipeline changed (make eval)."
echo "-- recent changes since last commit --"
git log --oneline -8 2>/dev/null || echo "(no git history yet)"
git diff --stat HEAD 2>/dev/null | tail -5 || true
echo "-- models referenced but possibly unattributed --"
grep -rnE "from_pretrained|snapshot_download|hf_hub|torch\.load|YAMNet|ollama pull" ml services apps 2>/dev/null | head -20 || echo "(none)"
