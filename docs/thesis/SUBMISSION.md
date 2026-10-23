# Submission notes

Everything below is reproducible from a clean clone with **no network access** except the
container images and Python packages.

## Hardware and provider

| Item | Value |
|---|---|
| Machine | Apple MacBook Pro (Apple M5 Pro, 16-core GPU, unified memory), macOS 26 |
| Container runtime | Docker Desktop 4.96.2 (engine 29.9.2, linux/arm64) |
| Graph database | `neo4j:5.26-community` (testcontainers, or `docker compose up -d neo4j`) |
| Inference provider | **none available during the work** — no server on `:8080`/`:8081`, no discrete GPU |
| Inference used in measurements | deterministic `ScriptedInference` stub (mock) |

Consequence, stated in the thesis as well: **WN_01 (TTFT) and WN_02 (VRAM) are unverified**.
Table 4.3 has no numbers and ch. 5 says so; no value in this repository was estimated or invented.

## Commands behind each artefact

| Artefact | Command | Output |
|---|---|---|
| Tables 4.4 (scale) | `uv run python bench/scale.py --agents 50,200,1000 --passes 100 --out benchmarks/scale.json` | `benchmarks/scale.json` |
| Tables 4.4/4.5 (matrix) | `uv run socius bench --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results` | `benchmarks/results/summary.csv` |
| Table 4.5 (ablations) | `uv run socius bench --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations` | `benchmarks/results/ablations/summary.csv` |
| Table 4.6 (consistency) | `uv run pytest tests/concurrency -q` and `uv run socius consistency-check --run benchmarks/evidence/run-1/trace.jsonl` | `tests/concurrency`, `consistency.json` |
| Determinism evidence | `uv run python bench/evidence.py --ticks 50 --seed 42 --runs 3 --out benchmarks/evidence` | `benchmarks/evidence/summary.json` |
| Figure in 4.7.6 (CLI) | `uv run socius view benchmarks/evidence/run-1/trace.jsonl --tick 1` | text output quoted in ch. 4 |
| Replay verification | `uv run socius replay benchmarks/evidence/run-1/trace.jsonl --verify-checksums` | `replay ok 50 ticks … digests verified` |

Every benchmark row carries `commit` (full hash), `dirty`, `hardware`, `provider` and `model`, so a
number can only be cited when `dirty=false` and the commit is unchanged in `src/`, `tests/`, `bench/`.

## Optional: external provider (X1, post-submission)

```bash
# requires LLM_BASE_URL + LLM_API_KEY in .env (never committed) and ALLOW_REMOTE=true in settings
uv run python bench/external_pilot.py --ticks 10 --pause 2 --out benchmarks/results/external
```

Result (`benchmarks/results/external/pilot.json`): `deepseek-flash`, `json_schema` unsupported →
`json_object` + schema in the prompt; 20 turns, 2 degraded, 50 % needed one repair, context 467.1 tok,
TTFT p50 ≈ 2.2 s / p95 ≈ 3.9 s. **Remote-only datapoint**: it does not verify WN_01 for the local
profile and says nothing about WN_02 (VRAM).

## Test and audit gates

```bash
uv sync --frozen
uv run ruff check . && uv run ruff format --check .
uv run mypy --strict src/socius_engine/domain src/socius_engine/graph \
    src/socius_engine/orchestrator src/socius_engine/inference src/socius_engine/adapters
uv run pytest tests/unit tests/contract tests/e2e -q      # 192
uv run pytest tests/integration -q                        # 44 (Docker)
uv run pytest tests/concurrency -q                        # 6 (120 runs)
python3 tools/audit_repo.py                               # 0 fail
```

## Known limitations

1. **No real-model measurement.** WN_01/WN_02 are unverified; the scale and matrix numbers measure
   orchestration and graph cost with a deterministic stub, not model latency.
2. **Vector baseline embedder.** `all-MiniLM-L6-v2` could not be downloaded; a deterministic
   hashing bag-of-words embedder stands in (`adapters/baselines.py`). The comparison therefore shows
   *context cost*, not retrieval quality; quality metrics (false matches, semantic validity,
   hallucinations) are unmeasured.
3. **Design deviation — concurrency.** Per-node optimistic versioning is the compare-and-set; the
   global `graph_version` is checked for exact equality only on the first turn of a tick, later turns
   of the same tick accept a non-decreasing version (documented in ch. 3 and 4.4).
4. **Maintenance Cypher exception.** `graph/maintenance.py` exposes reset/count/helper queries for the
   CLI, the benchmark harness and the concurrency suite; the product path has private sessions only.
5. **No optional web viewer.** The committed viewer is the `socius view` text renderer; the
   `viewer` compose profile was removed rather than shipped unimplemented.
6. **Warm-up/grammar ablation.** The grammar ablation is recorded as unmeasurable with the mock
   backend (there is no decoding constraint to disable).

## Repository map for the reviewer

- `src/socius_engine/` — core: `domain/`, `graph/`, `orchestrator/`, `inference/`, `simulation/`,
  `adapters/` (bench-only), `cli/`, `telemetry/`, `config/`.
- `tests/` — `unit/`, `contract/`, `integration/` (Neo4j), `concurrency/` (race suite), `e2e/`.
- `migrations/` — numbered Cypher DDL (`V001…V008`), content-addressed and immutable.
- `world/` — demo fixture; `bench/` — evidence and scale harnesses; `benchmarks/` — committed results.
- `docs/engineering/` — active state (`TASKS.md`, `BACKLOG.md`, `ARCHITECTURE.md`,
  `WORKFLOW.md`, `AUDIT_REPORT.md`, `AUDIT_ANSWERS.md`, `TECH_DEBT.md`).
- `docs/engineering/architecture/` — detailed architecture appendices.
- `docs/thesis/` — DOCX deliverable, chapter sources, revision and DOCX notes.
- `docs/guides/` — run guide.
