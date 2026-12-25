#!/bin/sh
# Manual "pre-commit check": lint, type-check, unit tests, secrets scan, large-file scan.
# Wired into .git/hooks/pre-commit. Run standalone with scripts/pre-commit.sh
set -e
status=0

echo "== lint =="
RUFF=$(command -v ruff || true)
if [ -z "$RUFF" ] && [ -x .venv/bin/ruff ]; then RUFF=.venv/bin/ruff; fi
if [ -n "$RUFF" ]; then "$RUFF" check . || status=1; else echo "ruff missing (skipped)"; fi
if command -v node >/dev/null 2>&1 && [ -d apps/web/node_modules ]; then (cd apps/web && npm run lint) || status=1; else echo "web lint skipped (no node_modules)"; fi

echo "== type-check =="
if [ -x .venv/bin/python ]; then (.venv/bin/python -m compileall -q services ml eval scripts) || status=1; else echo "python venv missing (skipped)"; fi

echo "== unit tests =="
PYT=$(command -v pytest || true)
if [ -z "$PYT" ] && [ -x .venv/bin/pytest ]; then PYT=.venv/bin/pytest; fi
if [ -n "$PYT" ]; then "$PYT" -q || status=1; else echo "pytest missing (skipped)"; fi

echo "== secrets scan =="
if grep -rInE "(github_pat_[A-Za-z0-9_]{20,}|sbp_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)" \
  --exclude-dir=.git --exclude-dir=.venv --exclude-dir=node_modules --exclude=.env --exclude=.env.example . ; then
  echo "SECRETS FOUND - commit blocked"; status=1
else echo "no secrets detected"; fi

echo "== large tracked files (>5MB) =="
git ls-files 2>/dev/null | while IFS= read -r p; do
  [ -f "$p" ] || continue
  sz=$(du -m "$p" 2>/dev/null | cut -f1)
  if [ "${sz:-0}" -gt 5 ]; then echo "$p ${sz}MB"; fi
done
exit $status
