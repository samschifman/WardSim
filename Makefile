# SPDX-License-Identifier: Apache-2.0
# WardSim developer task runner. See CONTRIBUTING.md.
# Python tasks use uv (https://docs.astral.sh/uv/); UI tasks use pnpm.

.DEFAULT_GOAL := help
.PHONY: help install lint format typecheck test test-integration schema check-licenses check-links ci clean openapi ig
.PHONY: lint-python lint-ui typecheck-python typecheck-ui test-python test-ui test-slow
.PHONY: compose-up compose-down compose-build compose-reset helm-lint images-multiarch

# Auto-detect container runtime (podman preferred, docker as fallback)
COMPOSE := $(shell command -v podman >/dev/null 2>&1 && echo "podman compose" || echo "docker compose")
COMPOSE_FILE := deploy/compose/compose.yaml
# Test paths for test-python; empty runs every testpath in pyproject.toml.
TESTS ?=

help: ## List available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| sort \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

install: ## Install Python (uv sync) and UI (pnpm) dependencies
	uv sync --all-packages
	cd ui && pnpm install

lint: lint-python lint-ui ## Lint Python (ruff) and UI (eslint)

lint-python: ## Lint Python (ruff)
	uv run ruff check .

lint-ui: ## Lint the UI (eslint)
	cd ui && pnpm run lint

format: ## Auto-format Python (ruff)
	uv run ruff format .

typecheck: typecheck-python typecheck-ui ## Type-check Python (mypy) and the UI (tsc)

typecheck-python: ## Type-check Python (mypy --strict)
	uv run mypy engine shared services judge calibrator trial docs/research/analysis

typecheck-ui: ## Type-check the UI (tsc)
	cd ui && pnpm run typecheck

test: test-python test-ui ## Run Python (pytest) and UI (vitest) tests

test-python: ## Run the Python tests, printing the 15 slowest (TESTS="content" for some only)
	uv run pytest -n auto --dist loadfile --durations=15 $(TESTS)

test-ui: ## Run the UI tests (vitest)
	cd ui && pnpm run test

openapi: ## Regenerate the API reference kept beside the guide
	uv run python -m wardsim_api.export_openapi docs/fhir-ig/reference/openapi.json

ig: ## Build the FHIR implementation guide's Shorthand with SUSHI (Apache-2.0; needs network)
	cd docs/fhir-ig && npx --yes fsh-sushi@3.21.1 build .

schema: ## Export contract and content JSON Schema to build/schema/
	uv run python -m wardsim_contracts.export_schema build/schema
	uv run python -m wardsim_content.export_schema build/schema

check-licenses: ## Verify SPDX headers on all source files
	python3 scripts/check_license_headers.py

check-links: ## Check that every relative link and docs/ path in tracked markdown resolves
	python3 scripts/check_doc_links.py

ci: check-licenses check-links lint typecheck test ## Run everything CI runs

compose-build: ## Build container images for the full stack
	$(COMPOSE) -f $(COMPOSE_FILE) build

images-multiarch: ## Build the two Python service images for amd64 and arm64, each as one manifest (H39)
	podman build --platform linux/amd64,linux/arm64 --manifest wardsim-sim-engine:multiarch -f services/sim-engine/Containerfile .
	podman build --platform linux/amd64,linux/arm64 --manifest wardsim-api:multiarch -f services/api/Containerfile .

compose-up: ## Start the full six-service stack
	$(COMPOSE) -f $(COMPOSE_FILE) up -d

compose-down: ## Stop the full stack
	$(COMPOSE) -f $(COMPOSE_FILE) down

compose-reset: ## Hard reset — stop stack, destroy volumes, restart
	$(COMPOSE) -f $(COMPOSE_FILE) down -v
	$(COMPOSE) -f $(COMPOSE_FILE) up -d

helm-lint: ## Lint the Helm chart
	helm lint deploy/helm/wardsim --set simEngine.image.repository=test --set api.image.repository=test --set ui.image.repository=test

# A test's ceiling is 1500 s here, not the suite's 600: the nightly runner has taken 3.4 times a
# laptop's time for the same test, and the slowest (six days of the clinical hospital, twice) is
# about 165 s on a laptop.
test-slow: ## Run the slow tier (multi-week runs, whole calibrations); nightly in CI
	uv run pytest -n auto --dist loadfile --durations=0 --timeout=1500 -m slow

test-integration: ## Run the real-stack tests: a HAPI started for them at WARDSIM_TEST_FHIR_BASE_URL (they empty it), NATS (JetStream) at NATS_URL
	uv run pytest -m "integration or nats"

clean: ## Remove caches and build artifacts
	rm -rf build dist .mypy_cache .ruff_cache .pytest_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
