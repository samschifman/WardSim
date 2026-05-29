# SPDX-License-Identifier: Apache-2.0
# WardSim developer task runner. See CONTRIBUTING.md.
# Python tasks use uv (https://docs.astral.sh/uv/); UI tasks use pnpm.

.DEFAULT_GOAL := help
.PHONY: help install lint format typecheck test test-integration schema check-licenses ci clean
.PHONY: compose-up compose-down

help: ## List available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| sort \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

install: ## Install Python (uv sync) and UI (pnpm) dependencies
	uv sync --all-packages
	cd ui && pnpm install

lint: ## Lint Python (ruff) and UI (eslint)
	uv run ruff check .
	cd ui && pnpm run lint

format: ## Auto-format Python (ruff)
	uv run ruff format .

typecheck: ## Type-check Python (mypy)
	uv run mypy shared services

test: ## Run Python (pytest) and UI (vitest) tests
	uv run pytest
	cd ui && pnpm run test

schema: ## Export wardsim_contracts JSON Schema to build/schema/
	uv run python -m wardsim_contracts.export_schema build/schema

check-licenses: ## Verify SPDX headers on all source files
	python3 scripts/check_license_headers.py

ci: lint typecheck test check-licenses ## Run everything CI runs

compose-up: ## Start EHR stack (postgres + hapi-fhir)
	podman compose -f deploy/compose/compose.yaml up -d

compose-down: ## Stop EHR stack
	podman compose -f deploy/compose/compose.yaml down

test-integration: ## Run integration tests (requires running compose stack)
	uv run pytest -m integration

clean: ## Remove caches and build artifacts
	rm -rf build dist .mypy_cache .ruff_cache .pytest_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
