ifeq ($(OS),Windows_NT)
PY ?= .venv/Scripts/python
PIP ?= .venv/Scripts/pip
else
PY ?= .venv/bin/python
PIP ?= .venv/bin/pip
endif

.PHONY: install test lint format web-install web-check web-dev api seed eval-demo package clean

install:
	$(PIP) install -e packages/sga-core -e packages/sga-synth -e packages/sga-llm -e packages/sga-rl -e apps/api

test:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check .
	$(PY) -m mypy

format:
	$(PY) -m ruff format .
	$(PY) -m ruff check . --fix

web-install:
	cd apps/web && npm ci

web-check:
	cd apps/web && npm run typecheck
	cd apps/web && npm run build

web-dev:
	cd apps/web && npm run dev

api:
	$(PY) -m uvicorn app.main:app --app-dir apps/api --reload --port 8000

seed:
	$(PY) -m app.seed

eval-demo:
	@for e in E1 E2 E3 E4 E5 E6; do \
		echo "=== $$e"; \
		$(PY) -m eval.cli --experiment $$e --config demo --out runs/demo/$$e --seed 7 || exit 1; \
	done

package:
	$(PY) scripts/package.py

clean:
	rm -rf runs dist .pytest_cache .mypy_cache .ruff_cache
