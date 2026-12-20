.PHONY: setup dev web test lint eval ingest train pre-commit update-docs

setup:
	@sh scripts/setup.sh

# Launch the web app (apps/web). Node lives user-space at ~/.local/node/bin
# (no Homebrew); prepend it so `make dev` works from a fresh shell.
dev:
	@echo "API (once code exists): uv run --project services/api uvicorn fixfirst.main:app --reload --port $${API_PORT:-8000}"
	@echo "Starting web dev server at http://localhost:$${WEB_PORT:-5173} ..."
	@$(MAKE) web

web:
	@PATH="$$HOME/.local/node/bin:$$PATH"; \
	if [ ! -d apps/web/node_modules ]; then echo "Installing web deps..."; (cd apps/web && npm install --no-audit --no-fund); fi; \
	cd apps/web && npm run dev

test:
	@if [ -x .venv/bin/pytest ]; then .venv/bin/pytest -q; elif command -v pytest >/dev/null 2>&1; then pytest -q; else echo "pytest missing - run: make setup"; fi

lint:
	@if command -v ruff >/dev/null 2>&1; then ruff check .; else echo "ruff missing - install with: uv tool install ruff"; fi
	@if [ -x "$$HOME/.local/node/bin/node" ] && [ -d apps/web/node_modules ]; then cd apps/web && npm run lint; else echo "web lint skipped (node_modules absent)"; fi

ingest:
	@if [ -x .venv/bin/python ]; then .venv/bin/python -m ml.ingest; else echo "venv missing - run: make setup"; fi

train:
	@echo "builds retrieval index + trains/calibrates the outcome model into weights/ (spec S2, once code exists)"

eval:
	@echo "runs eval/scripts harness into eval/results/ once implemented (skill: run-evaluation)"

pre-commit:
	@sh scripts/pre-commit.sh

update-docs:
	@sh scripts/update-docs.sh
