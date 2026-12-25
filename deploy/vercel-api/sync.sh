#!/usr/bin/env bash
# Regenerate the deploy bundle from the canonical source, then (optionally) deploy.
#
# The FixFirst API code lives in services/api/fixfirst and the safety knowledge
# base lives in kb/ — those are the single source of truth. Vercel's Python
# builder can only bundle files that sit next to the entrypoint, so this script
# copies them in here. The copies are gitignored build artifacts, never edited
# by hand and never committed.
#
# Usage:
#   ./sync.sh          # refresh the fixfirst/ and kb/ copies
#   ./sync.sh --deploy # refresh, then `vercel --prod` (requires `vercel link` once)
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/../.." && pwd)"

echo "Syncing fixfirst/ from services/api/fixfirst ..."
rm -rf "$HERE/fixfirst"
rsync -a --exclude='__pycache__' "$REPO_ROOT/services/api/fixfirst/" "$HERE/fixfirst/"

echo "Syncing kb/ from repo kb ..."
rm -rf "$HERE/kb"
mkdir -p "$HERE/kb"
cp "$REPO_ROOT/kb/"*.yaml "$HERE/kb/"

echo "Bundle ready in $HERE"

if [[ "${1:-}" == "--deploy" ]]; then
  echo "Deploying to Vercel (production) ..."
  ( cd "$HERE" && vercel --prod )
fi
