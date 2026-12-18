#!/bin/sh
# FixFirst setup: Python env via uv (Node added later per README instructions).
set -e
command -v uv >/dev/null 2>&1 || { echo "uv missing - install from https://docs.astral.sh/uv/"; exit 1; }
uv venv --python 3.12 .venv
# Dependencies land in services/api/pyproject.toml; install once it exists:
if [ -f services/api/pyproject.toml ]; then uv pip install -e services/api; else echo "no services/api/pyproject.toml yet; python env created only"; fi
cp -n .env.example .env 2>/dev/null || true
echo "setup complete"
