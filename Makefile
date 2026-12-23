# Local runtime (uv + CPython) bundled in .runtime/ so no system Python/uv is required.
UV := $(shell command -v uv 2>/dev/null || echo $(CURDIR)/.runtime/bin/uv)
export UV_PYTHON_INSTALL_DIR := $(CURDIR)/.runtime/python
# Default caches to per-worktree, gitignored paths: inside a role sandbox the shared
# .runtime/cache is read-only, so bare `make audit/lint/typecheck` would fail on cache locks.
# Honor an explicit override only when it is writable; otherwise fall back to .venv/.cache.
# (role.sh exports UV_CACHE_DIR=<shared .runtime/cache>, which is read-only in the sandbox).
cache_dir = $(shell d='$(1)'; if [ -n "$$d" ] && mkdir -p "$$d" 2>/dev/null && [ -w "$$d" ]; then printf '%s' "$$d"; else printf '%s' '$(2)'; fi)
UV_CACHE_DIR := $(call cache_dir,$(UV_CACHE_DIR),$(CURDIR)/.venv/.cache/uv)
RUFF_CACHE_DIR := $(call cache_dir,$(RUFF_CACHE_DIR),$(CURDIR)/.venv/.cache/ruff)
MYPY_CACHE_DIR := $(call cache_dir,$(MYPY_CACHE_DIR),$(CURDIR)/.venv/.cache/mypy)
export UV_CACHE_DIR RUFF_CACHE_DIR MYPY_CACHE_DIR

.PHONY: up up-provider down logs init init-world gen-world run run-scale conflict-test view replay test test-race test-workflow test-sandbox test-prompts coverage-ratchet lint typecheck typecheck-extensions consistency bench bench-ablations bench-scale evidence viewer build preflight audit bootstrap doctor test-fast test-full

# --- Local dev loop ---
# `make bootstrap` is idempotent: syncs the bundled runtime/venv (offline first where the local
# cache allows), creates .env from .env.example only when absent (never overwrites an existing
# .env, never echoes its values) and prints the next steps.
bootstrap:
	@echo "== bootstrap: syncing runtime/venv (offline first, then online fallback) =="
	$(UV) sync --frozen --offline || $(UV) sync --frozen
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		chmod 600 .env 2>/dev/null || true; \
		echo "bootstrap: created .env from .env.example (gitignored; never commit secrets)"; \
	else \
		echo "bootstrap: .env already exists — left unchanged"; \
	fi
	@echo "Next steps:"
	@echo "  make doctor"
	@echo "  make test-fast"
	@$(MAKE) --no-print-directory doctor || true

# `make doctor` names what is missing; it still reports a missing .venv because it falls back to
# uv/system python when .venv/bin/python is absent.
doctor:        ; @if [ -x .venv/bin/python ]; then .venv/bin/python tools/doctor.py; elif [ -x "$(UV)" ]; then "$(UV)" run --no-project python tools/doctor.py; else python3 tools/doctor.py; fi

# --- Infrastructure ---
up:            ; docker compose up -d neo4j
up-provider:   ; docker compose --profile provider up -d llama-cpp
down:          ; docker compose down
logs:          ; docker compose logs -f

# --- World / DB ---
init:          ; $(UV) run socius db init --seed 42 --reset
init-world:    ; $(UV) run socius init-world --scenario demo --seed 42 --reset
gen-world:     ; $(UV) run socius gen-world --agents 1000 --seed 42 --cognitive-ratio 0.05 --out scenarios/generated/village-42.json

# --- Simulation ---
run:           ; $(UV) run socius run --scenario demo --ticks 50 --seed 42 --out traces/
run-scale:     ; $(UV) run socius run --scenario scale --ticks 100 --seed 42 --batch-size 16 --out traces/scale-42
bench-scale:   ; $(UV) run python benchmarks/harness/scale.py --agents 200,1000 --passes 10,100 --out benchmarks/scale.json
conflict-test: ; $(UV) run socius conflict-test --suite all --seed 42 --repeat 20 --out traces/conflict-42 --json
view:          ; $(UV) run socius view traces/demo-42/trace.jsonl --tui
replay:        ; $(UV) run socius replay traces/demo-42/trace.jsonl --verify-checksums

# --- Quality gates ---
consistency:   ; $(UV) run socius consistency-check --run benchmarks/evidence/run-1/trace.jsonl --out benchmarks/evidence
preflight:     ; automation/workflow/preflight.sh
audit:         ; $(UV) run python tools/audit_repo.py
test:          ; $(UV) run pytest tests/unit tests/integration tests/contract -q
# `make test-fast` is Docker-free: tests/e2e uses the NullAdapter only (no Neo4j/testcontainers).
test-fast:     ; $(UV) run pytest tests/unit tests/contract tests/e2e -q
# `make test-full` prerequisites: Docker (testcontainers Neo4j) for tests/integration and
# tests/concurrency; Node 22 + npm for the workflow/prompt/sandbox script tests.
test-full:
	@echo "== test-full: prerequisites — Docker (Neo4j testcontainers) for integration+concurrency, Node 22 for script tests =="
	$(UV) run pytest tests/unit tests/contract tests/e2e -q
	$(UV) run pytest tests/integration -q
	$(UV) run pytest tests/concurrency -q
	@echo "== workflow script tests (bash automation/tests/test-workflow.sh) =="
	bash automation/tests/test-workflow.sh
	@echo "== prompt consistency tests (node automation/tests/test-prompt-consistency.mjs) =="
	node automation/tests/test-prompt-consistency.mjs
	@echo "== sandbox extension tests (automation/tests/test-sandbox.ts) =="
	@if [ -x node_modules/.bin/tsx ]; then \
		node_modules/.bin/tsx automation/tests/test-sandbox.ts; \
	else \
		echo "SKIP test-sandbox.ts: local tsx not installed (run make typecheck-extensions or npm install first)"; \
	fi
test-race:     ; $(UV) run pytest tests/concurrency -q --repeat 20
coverage-ratchet:
	@mkdir -p .venv/.cache/coverage
	COVERAGE_FILE=.venv/.cache/coverage/.coverage $(UV) run pytest tests/unit tests/contract tests/e2e -q \
		--cov=socius_engine.graph.writer \
		--cov=socius_engine.orchestrator.gatekeeper \
		--cov=socius_engine.orchestrator.validators \
		--cov=socius_engine.graph.budget \
		--cov=socius_engine.graph.serializer \
		--cov-branch \
		--cov-report=json:.venv/.cache/coverage/coverage.json \
		--cov-report=
	$(UV) run python tests/coverage_ratchet.py \
		--coverage-json .venv/.cache/coverage/coverage.json \
		--baseline tests/coverage_baseline.json
test-workflow: ; bash automation/tests/test-workflow.sh
test-sandbox:  ; if [ -x node_modules/.bin/tsx ]; then node_modules/.bin/tsx automation/tests/test-sandbox.ts; else npx --yes tsx automation/tests/test-sandbox.ts; fi
test-prompts:  ; node automation/tests/test-prompt-consistency.mjs
typecheck-extensions: ; if [ ! -x node_modules/.bin/tsc ]; then npm install --no-save --no-package-lock --no-audit --no-fund typescript@7.1.2 @types/node@26.6.12 typebox@1.3.27; fi && node_modules/.bin/tsc -p automation/tests/tsconfig.types.json
lint:          ; $(UV) run ruff check . && $(UV) run ruff format --check .
typecheck:     ; $(UV) run mypy --strict src/socius_engine && $(UV) run mypy --strict --follow-imports=silent tests/conftest.py tests/helpers.py

# --- Benchmarks ---
# Benchmarks land in M8; until then the scale measurement is the committed artefact.
bench:         ; $(UV) run socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench-ablations: ; $(UV) run socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
evidence:      ; $(UV) run python benchmarks/harness/evidence.py --ticks 50 --seed 42 --out benchmarks/evidence

# --- Optional reference viewer (committed text trace viewer; there is no browser UI) ---
viewer:        ; $(UV) run python tools/watch_trace.py traces/demo-42/trace.jsonl --follow

# --- Packaging ---
build:         ; $(UV) build
