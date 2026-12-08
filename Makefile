# Common development tasks. `make help` lists them.
PYTHON ?= python3
RUFF ?= $(shell command -v ruff >/dev/null 2>&1 && echo ruff || echo uvx ruff)
CONTAINER ?= $(shell command -v podman >/dev/null 2>&1 && echo podman || echo docker)
VERSION := $(shell sed -n 's/^__version__ = "\(.*\)"/\1/p' src/ngenuity_for_linux/__init__.py)
export PYTHONPATH := src

.PHONY: help run demo test e2e lint format dist pyz packages container check clean

help: ## Show this list
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "} {printf "  %-10s %s\n", $$1, $$2}'

run: ## Start the program with the keyboard
	$(PYTHON) -m ngenuity_for_linux

demo: ## Start the interface without the keyboard (nothing is sent to USB)
	$(PYTHON) -m ngenuity_for_linux --demo

test: ## Run the Python tests
	$(PYTHON) -m unittest discover -s tests

e2e: ## Run the browser tests (first: npm ci && npx playwright install)
	npx playwright test

lint: ## Check formatting and lint the Python and JavaScript code
	$(RUFF) check src tests packaging scripts
	$(RUFF) format --check src tests packaging scripts
	npx prettier --check .
	npx eslint .

format: ## Format the Python and JavaScript code
	$(RUFF) format src tests packaging scripts
	$(RUFF) check --fix src tests packaging scripts
	npx prettier --write .

dist: ## Build the wheel and the source archive into dist/ (needs uv)
	uv build

pyz: ## Build the single-file app dist/ngenuity-for-linux-VERSION.pyz
	$(PYTHON) packaging/build_zipapp.py

packages: ## Build the .deb, .rpm and Arch Linux packages into dist/ (needs Docker or Podman)
	$(PYTHON) packaging/stage.py
	mkdir -p dist
	for packager in deb rpm archlinux; do \
	  $(CONTAINER) run --rm --user "$$(id -u):$$(id -g)" -v "$(CURDIR):/work:Z" -w /work -e VERSION=$(VERSION) \
	    docker.io/goreleaser/nfpm:v2.49.0 package --config packaging/nfpm.yaml --packager $$packager --target dist/ || exit 1; \
	done

container: ## Build the container image ngenuity-for-linux:VERSION
	$(CONTAINER) build -f Containerfile -t ngenuity-for-linux:$(VERSION) .

check: lint test ## Lint and run the Python tests

clean: ## Remove the build outputs
	rm -rf build dist src/*.egg-info test-results playwright-report
