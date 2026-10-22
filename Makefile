.PHONY: up up-provider down init init-world gen-world run run-scale conflict-test view replay test test-race lint typecheck bench bench-ablations viewer audit

# --- Infrastructure ---
up:            ; docker compose up -d neo4j
up-provider:   ; docker compose --profile provider up -d llama-cpp
down:          ; docker compose down
logs:          ; docker compose logs -f

# --- World / DB ---
init:          ; uv run socius db init --seed 42 --reset
init-world:    ; uv run socius init-world --scenario demo --seed 42 --reset
gen-world:     ; uv run socius gen-world --agents 1000 --seed 42 --cognitive-ratio 0.05 --out scenarios/generated/village-42.yaml

# --- Simulation ---
run:           ; uv run socius run --scenario demo --ticks 50 --seed 42 --out traces/
run-scale:     ; uv run socius run --scenario scale --ticks 100 --seed 42 --batch-size 16 --out traces/scale-42
bench-scale:   ; uv run python bench/scale.py --agents 200,1000 --passes 10,100 --out benchmarks/scale.json
conflict-test: ; uv run socius conflict-test --suite all --seed 42 --repeat 20 --out traces/conflict-42 --json
view:          ; uv run socius view traces/demo-42/trace.jsonl --tui
replay:        ; uv run socius replay traces/demo-42/trace.jsonl --verify-checksums

# --- Quality gates ---
audit:         ; python3 tools/audit_repo.py
test:          ; uv run pytest tests/unit tests/integration tests/contract -q
test-race:     ; uv run pytest tests/concurrency -q --repeat 20
lint:          ; uv run ruff check . && uv run ruff format --check .
typecheck:     ; uv run mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference

# --- Benchmarks ---
bench:         ; uv run socius bench --scenarios demo,scale-200 --configs graphrag,vector,full --seeds 1,2,3,4,5 --out benchmarks/results
bench-ablations: ; uv run socius bench --scenarios scale-200 --configs graphrag --ablations activation,batching,grammar --seeds 1,2,3,4,5 --out benchmarks/results/ablations

# --- Optional reference viewer ---
viewer:        ; cd ui && npm run dev
