.PHONY: setup dev api web test lint eval ingest train pre-commit update-docs

setup:
	@sh scripts/setup.sh

# Launch the full local app: API in the background + web dev server in front.
# The web dev server proxies /api to the API (VITE_API_TARGET). Node lives
# user-space at ~/.local/node/bin (no Homebrew); prepend it where needed.
dev:
	@if [ -x .venv/bin/uvicorn ]; then \
		echo "API: http://localhost:$${API_PORT:-8000}/api/health (background)"; \
		PYTHONPATH=services/api .venv/bin/uvicorn fixfirst.main:app --port $${API_PORT:-8000} & \
	else \
		echo "venv missing - run: make setup"; \
	fi
	@echo "Web: http://localhost:$${WEB_PORT:-5173}"
	@$(MAKE) web

# Run just the FastAPI backend (foreground, with reload).
api:
	@if [ -x .venv/bin/uvicorn ]; then \
		echo "API: http://localhost:$${API_PORT:-8000}/api/health"; \
		PYTHONPATH=services/api .venv/bin/uvicorn fixfirst.main:app --reload --port $${API_PORT:-8000}; \
	else \
		echo "venv missing - run: make setup (or: uv run --project services/api uvicorn fixfirst.main:app)"; \
	fi

# Run just the web dev server (apps/web).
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
	@if [ -x .venv/bin/python ]; then .venv/bin/python -m ml.train; else echo "venv missing - run: make setup"; fi

eval:
	@if [ -x .venv/bin/python ]; then .venv/bin/python -m eval.scripts.run_eval; else echo "venv missing - run: make setup"; fi

pre-commit:
	@sh scripts/pre-commit.sh

update-docs:
	@sh scripts/update-docs.sh
