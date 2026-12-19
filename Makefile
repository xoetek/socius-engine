# Local runtime (uv + CPython) bundled in .runtime/ so no system Python/uv is required.
UV := $(shell command -v uv 2>/dev/null || echo $(CURDIR)/.runtime/bin/uv)
export UV_PYTHON_INSTALL_DIR := $(CURDIR)/.runtime/python
export UV_CACHE_DIR := $(CURDIR)/.runtime/cache

.PHONY: up up-provider down init init-world gen-world run run-scale conflict-test view replay test test-race test-workflow test-sandbox test-prompts lint typecheck typecheck-extensions consistency bench bench-ablations bench-scale evidence viewer preflight audit

# --- Infrastructure ---
up:            ; docker compose up -d neo4j
up-provider:   ; docker compose --profile provider up -d llama-cpp
down:          ; docker compose down
logs:          ; docker compose logs -f

# --- World / DB ---
init:          ; $(UV) run socius db init --seed 42 --reset
init-world:    ; $(UV) run socius init-world --scenario demo --seed 42 --reset
gen-world:     ; $(UV) run socius gen-world --agents 1000 --seed 42 --cognitive-ratio 0.05 --out scenarios/generated/village-42.yaml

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
test-race:     ; $(UV) run pytest tests/concurrency -q --repeat 20
test-workflow: ; bash automation/tests/test-workflow.sh
test-sandbox:  ; npx --yes tsx automation/tests/test-sandbox.ts
test-prompts:  ; node automation/tests/test-prompt-consistency.mjs
typecheck-extensions: ; npm install --no-save --no-package-lock --no-audit --no-fund typescript@7.1.2 @types/node@26.6.12 typebox@1.3.27 && npx tsc -p automation/tests/tsconfig.types.json
lint:          ; $(UV) run ruff check . && $(UV) run ruff format --check .
typecheck:     ; $(UV) run mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference

# --- Benchmarks ---
# Benchmarks land in M8; until then the scale measurement is the committed artefact.
bench:         ; $(UV) run socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench-ablations: ; $(UV) run socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
evidence:      ; $(UV) run python benchmarks/harness/evidence.py --ticks 50 --seed 42 --out benchmarks/evidence

# --- Optional reference viewer ---
viewer:        ; cd ui && npm run dev
