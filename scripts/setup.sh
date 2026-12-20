#!/bin/sh
# FixFirst setup: Python env via uv (Node added later per README instructions).
set -e
command -v uv >/dev/null 2>&1 || { echo "uv missing - install from https://docs.astral.sh/uv/"; exit 1; }
uv venv --python 3.12 .venv
# Install the project (offline/ML deps) + dev tools from the root pyproject.
if [ -f pyproject.toml ]; then uv pip install --python .venv -e ".[dev]"; else echo "no pyproject.toml yet; python env created only"; fi
cp -n .env.example .env 2>/dev/null || true
echo "setup complete"
