# Running socius-engine from a fresh repo root

This is the practical, copy-paste guide. No GUI: the output is the CLI, the trace, the graph and the reports.

> Note: the DeepSeek/remote-provider wiring (`X1`) shipped and is archived in the gate history. The local/mock path is selected with `--mock`; a real provider runs when configured in `.env` (see §3/§6).

## 0. Prerequisites

- macOS/Linux with Docker Desktop (or Docker Engine + compose)
- Python is provided by `uv` (3.11 is installed automatically from the lockfile)
- Network access for `uv sync` and, if used, the model API

```bash
cd /path/to/socius-engine
```

## 1. uv: bundled runtime or install

This repo may contain a **local, git-ignored runtime** in `.runtime/` (uv + CPython 3.11). If present,
you need neither system Python nor a global uv:

```bash
. automation/runtime/use-runtime.sh      # puts .runtime/bin on PATH and points uv at the local Python/cache
uv --version
```

The Makefile also detects it automatically (`UV := $(command -v uv || echo $(CURDIR)/.runtime/bin/uv)`),
so `make audit`, `make init-world`, `make test` work without sourcing anything.

Otherwise install uv (it brings its own Python 3.11):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
# or: python3 -m pip install --user uv
uv --version
```

## 2. Install the project (Python 3.11 + lockfile)

```bash
uv sync --frozen
uv run python -V          # expect 3.11.x
```

If `--frozen` complains about the lockfile, `uv lock && uv sync` once.

## 3. Configure `.env`

`cp .env.example .env` if you do not have one, then edit:

```dotenv
# Neo4j (compose uses the same variable for NEO4J_AUTH)
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=socius
NEO4J_DATABASE=neo4j

# Model provider
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL_ALIAS=deepseek-flash
LLM_API_KEY=...                    # never commit this file
ALLOW_REMOTE=true                  # required for any non-localhost URL

# Remote latency is ~2–3 s, so raise the local SLO defaults
LLM_TIMEOUT_MS=60000
TTFT_BUDGET_MS=30000

# Determinism / budgets
LLM_SEED=42
MAX_CONTEXT_TOKENS=1200
BATCH_SIZE=16
COGNITIVE_BUDGET=160
```

`LLM_SYSTEM2_*` is only needed when the narrator is wired into the run; the CLI run currently uses System 1, so the key is unused there.

`.env` is git-ignored. Do not paste keys into issues or commits.

## 4. Start Neo4j (the only required service)

```bash
make up
docker compose ps          # socius-neo4j should be healthy
```

`make up` starts Neo4j only. The reference `llama-cpp` provider is optional (`make up-provider`) and is not needed for DeepSeek.

## 5. Initialise the world (migrations + demo seed)

```bash
make init-world
# equivalent:
# uv run socius init-world --scenario demo --seed 42 --reset
```

You should see the migration list and the seeded agents/locations/facts/tasks.

## 6. Run the simulation

Deterministic, free, no API:

```bash
uv run socius run --scenario demo --ticks 20 --mock
```

Real model (DeepSeek):

```bash
uv run socius run --scenario demo --ticks 5
```

Options:

```text
--scenario demo            world fixture
--ticks N                  number of ticks
--seed 42                  session seed (determinism)
--out traces/              trace root; output is traces/<scenario>-<seed>/trace.jsonl
--adapter scripted|null    ScriptedAdapter (3 agents / 2 locations) or NullAdapter
--mock                     deterministic mock inference, no network
--depth 2                   GraphRAG traversal depth (1..3)
```

Expected output ends with:

```text
run complete N ticks → traces/demo-42/trace.jsonl
committed turns=... degraded=...
```

A remote run with correct timeouts should have `degraded` near zero. If every turn is degraded, raise `TTFT_BUDGET_MS`/`LLM_TIMEOUT_MS` or check the API key.

## 7. Watch it live

`socius run` is batch: it prints a summary at the end and writes one JSONL record per tick. To watch it while it runs, use two terminals:

```bash
# terminal 1
uv run socius run --scenario demo --ticks 50 --out traces/live

# terminal 2 (follows the append-only trace)
uv run python tools/watch_trace.py traces/live/demo-42/trace.jsonl --follow
```

Add `--from-start` to print the ticks already written. The output shows tick, status, ACTIVE count, degraded flag, commands, and per-agent action/attempts/context/TTFT/errors.

For the graph, keep Neo4j Browser open and re-run a query after a few ticks (there is no push-based graph view); for example:

```cypher
MATCH (a:Agent)-[r:LOCATED_IN]->(l:Location) WHERE r.valid_to_tick IS NULL RETURN a, r, l
```

The trace is append-only; use a fresh `--out` directory per run, or the live viewer will show both runs.

## 8. Inspect what happened

```bash
# per-tick view: agent, action, attempts, degraded, context tokens, commands
uv run socius view traces/demo-42/trace.jsonl --tick 5

# verify the recorded digests (integrity of the log, not a regeneration of the model's decisions)
uv run socius replay traces/demo-42/trace.jsonl --verify-checksums

# invariants + trace checks
uv run socius consistency-check --run traces/demo-42/trace.jsonl

# or open the graph in a browser
open http://localhost:7474     # user/password from .env
```

Useful Cypher in the Neo4j Browser:

```cypher
MATCH (a:Agent) RETURN a.key, a.location_key, a.last_think_tick ORDER BY a.key;
MATCH (a:Agent)-[r:LOCATED_IN]->(l:Location) WHERE r.valid_to_tick IS NULL RETURN a.key, l.key;
MATCH (f:Fact) WHERE f.truth = 'claim' RETURN f.key, f.predicate, f.statement;
```

## 9. Repeatable runs / reset

```bash
# wipe the graph and reseed
uv run socius init-world --scenario demo --seed 42 --reset

# stop Neo4j
make down
```

## 10. Optional: remote pilot (quality + remote TTFT)

This starts its own throwaway Neo4j via testcontainers (Docker required), so it does **not** need `make up`:

```bash
uv run python benchmarks/harness/external_pilot.py --ticks 5 --out benchmarks/results/external
```

It prints provider/capabilities and writes `pilot.json` + `pilot-trace.jsonl` with turns, degraded, repair rate, context tokens, TTFT per turn. Results are marked `dirty=true` until the X1 changes are committed — they are valid for “does it work”, not for citation.

## 11. Quality gates (optional but recommended)

```bash
make audit        # docs/claims/benchmark provenance; must be 0 fail
make test         # unit + contract + integration (Docker/testcontainers)
make test-race    # six concurrency scenarios × 20
make lint
make typecheck
```

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `uv: command not found` | install uv (step 1) or use `/tmp/uvtool/bin/uv` if that is where you installed it |
| `ValueError: allow_remote=False ... base_url is not loopback` | set `ALLOW_REMOTE=true` in `.env` |
| `401` / `AuthenticationError` | `LLM_API_KEY` missing/incorrect; verify `curl -H "Authorization: Bearer $LLM_API_KEY" https://api.deepseek.com/v1/models` |
| `degraded=1` on every turn | remote TTFT > `TTFT_BUDGET_MS`; raise it (and `LLM_TIMEOUT_MS`) |
| `make up` unhealthy | Docker Desktop not running, or port 7687 already in use |
| `init-world` fails “world already initialised” | add `--reset` (or `--force`) |
| empty/truncated JSON from the model | JSON-object mode only guarantees syntax; increase `max_tokens` / check the repair rate in the trace |
| `testcontainers` errors | Docker daemon unavailable; `make test` needs it for integration/race tests |

## What is not available yet

- No web UI; use `socius view` / Neo4j Browser.
- No runtime agent spawning; agents come from the seeded world.
- No local TTFT/VRAM verification: WN_01/WN_02 remain unverified; DeepSeek gives a remote datapoint only.
