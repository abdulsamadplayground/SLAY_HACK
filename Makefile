.PHONY: setup dev test lint eval pre-commit update-docs

setup:
	@sh scripts/setup.sh

dev:
	@echo "API: uv run --project services/api uvicorn fixfirst.main:app --reload (once code exists)"
	@echo "Web: cd apps/web && npm run dev (once code exists)"

test:
	@if [ -x .venv/bin/pytest ]; then .venv/bin/pytest -q; elif command -v pytest >/dev/null 2>&1; then pytest -q; else echo "pytest missing - run: make setup"; fi

lint:
	@if command -v ruff >/dev/null 2>&1; then ruff check .; else echo "ruff missing - install with: uv tool install ruff"; fi
	@if command -v node >/dev/null 2>&1 && [ -d apps/web/node_modules ]; then cd apps/web && npm run lint; else echo "web lint skipped (node/node_modules absent)"; fi

eval:
	@echo "runs eval/scripts harness into eval/results/ once implemented (skill: run-evaluation)"

pre-commit:
	@sh scripts/pre-commit.sh

update-docs:
	@sh scripts/update-docs.sh
