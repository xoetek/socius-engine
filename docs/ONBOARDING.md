# Onboarding — start here

`socius-engine` is a **headless, deterministic orchestrator** for multi-agent simulation: a Neo4j LPG
is the single source of truth (SSoT), a topology/visibility-scoped GraphRAG retriever renders each
agent's ego subgraph, and a hybrid inference layer (System 1 per turn, System 2 in the background)
only ever *proposes* — the deterministic gatekeeper commits. The orchestrator, commit path and
replay are deterministic; the model's decisions are sampled and deliberately not reproducible.

Read next: [`README.md`](README.md) (docs map) · [`engineering/ARCHITECTURE.md`](engineering/ARCHITECTURE.md)
(design of record) · [`REPO_MAP.md`](REPO_MAP.md) (one-page layout) ·
[`guides/RUN_GUIDE.md`](guides/RUN_GUIDE.md) (how to run it) ·
[`CONTRIBUTING.md`](CONTRIBUTING.md) (how to work in the tree).

## The layered view

The layers below are the ones named in
[`engineering/ARCHITECTURE.md`](engineering/ARCHITECTURE.md) §3.2 (layered view) and §3.3 (component
map). Layer 1 owns I/O; layers 2–4 are the deterministic core.

| Layer | Owns | Where the code lives |
|---|---|---|
| 1. Interface & environment (adapter-owned) | observations in, validated commands out; transport | `src/socius_engine/simulation/adapter.py` (`BaseEnvironmentAdapter` at `:146`), `src/socius_engine/api/` (`engine.py`, `session.py`, `binding.py`, `driver_lock.py`, `view.py`), `src/socius_engine/cli/` |
| 2. Deterministic orchestrator (core) | tick state machine, activation, retrieval, context, validation, commit, dispatch | `src/socius_engine/orchestrator/` (`tick_engine.py`, `activation.py`, `turn.py`, `context_builder.py`, `validators.py`, `gatekeeper.py`, `executor.py`, `batching.py`, `synthesizer.py`, `consistency.py`), `src/socius_engine/graph/` (`queries.py`, `retriever.py`, `budget.py`, `serializer.py`) |
| 3. Hybrid inference (System 1 / System 2) | talks HTTP to a provider; never loads weights, never writes | `src/socius_engine/inference/` (`client.py`, `capabilities.py`, `grammar.py`, `mock.py`, `factory.py`) |
| 4. Persistence (Neo4j LPG SSoT) | truth · beliefs · tasks · events; only `Writer` mutates | `src/socius_engine/graph/` (`writer.py`, `repository.py`, `seed.py`, `migrations.py`, `cypher/{read,write,checks}/`), `migrations/`, `world/demo_v1.json` |

Shared contracts sit in `src/socius_engine/domain/` (Pydantic models, the action union, prompts in
`prompts_pl.py`, errors, invariants); `src/socius_engine/config/settings.py` holds configuration and
`src/socius_engine/telemetry/` holds timing/tracing.

## The first files to read

1. [`REPO_MAP.md`](REPO_MAP.md) — one page: where everything lives.
2. [`engineering/ARCHITECTURE.md`](engineering/ARCHITECTURE.md) §3 (architecture: principles, layered
   view, component map, read → infer → write lifecycle).
3. `src/socius_engine/orchestrator/tick_engine.py` — the first source file. `TickEngine.run_tick`
   (`:186`) is the whole tick in one function; `TickEngine.run` (`:183`) loops it.
4. Then the two invariants the rest of the tree is built around:
   - **one writer:** `src/socius_engine/graph/writer.py` — class `Writer` at `:122`, with
     `commit_turn` (`:131`), `seal_tick` (`:144`) and the transaction body `_commit` (`:154`);
   - **deterministic gatekeeper:** `src/socius_engine/orchestrator/gatekeeper.py` — class
     `TransactionGatekeeper` at `:476`, commit entry `commit_turn` (`:494`).

## How a tick flows

`TickEngine.run_tick` (`src/socius_engine/orchestrator/tick_engine.py:186`) runs five stages. The
stage names and their contents are disclosed in the `stage_ms` comment block
(`orchestrator/tick_engine.py:218-230`, dict at `:226`), and each stage boundary is marked with
`_mark_stage` (`:235`) at `:334` (observe), `:357` (activate), `:580` (turns), `:592` (commit) and
`:627` (dispatch).

**Observe** — the S2 barrier commits a staged System 2 proposal first (`_commit_system2_barrier`,
`orchestrator/tick_lifecycle.py:52`, called at `tick_engine.py:255`); the arrival pass completes
journeys before activation (`_arrival_pass`, `orchestrator/tick_arrivals.py:24`); the adapter drain
is bounded by the tick deadline and recorded ingress replays without the adapter
(`_ingest_external_rows`, `orchestrator/tick_ingress.py:60`, source `BaseEnvironmentAdapter` at
`simulation/adapter.py:146`); the queue is then frozen (`EventQueue.freeze`,
`orchestrator/event_queue.py:43`). Human participant input (D59) is drained at the same boundary:
player dialogue commits through the normal validator → gatekeeper → `Writer` path
(`_process_player_dialogues`, `orchestrator/tick_player.py:93`), possession actions replace the
bound agent's S1 turn.

**Activate** — `ActivationScheduler.activate` (`orchestrator/activation.py:94`) is deterministic: it
reads `activation_signals` (`graph/cypher/read/activation_signals.cypher`, via `_signals` at
`orchestrator/tick_turns.py:212`), keeps at most `cognitive_budget` agents active per tick (D75;
default 8, cap check at `activation.py:146`) and defers the rest to routine records. Failing to read
signals fails closed (`fail_closed_plan`), never open.

**Turns** — `TurnRunner` (`orchestrator/turn.py:120`) splits `prepare` (`:171`) from
`run_prepared` (`:479`): prepare reads the ego subgraph, builds the context and the prompt messages;
run-prepared calls the model, validates, repairs (at most the configured cap) and commits.
Supporting modules: `orchestrator/prompt_assembly.py` (`build_turn_messages` `:30`),
`orchestrator/turn_envelope.py` (payload normalisation, `:159`/`:217`), `orchestrator/turn_repair.py`
(repair texts). Context build is `ContextBuilder.build` (`orchestrator/context_builder.py:173`);
admission is fail-closed (`_admission_map` `:329`) and assembly is budget-ordered (`_assemble` `:380`)
against `Budget` (`graph/budget.py:28`, `select` at `:62`). Validation is two gates:
`GrammarValidator` (`orchestrator/validators.py:436`, `validate` `:439`) and `SemanticValidator`
(`:540`, `validate` `:546`). Batched ticks go through `BatchCoordinator.run`
(`orchestrator/batching.py:61`).

**Commit** — `TransactionGatekeeper.commit_turn` (`orchestrator/gatekeeper.py:494`) turns validated
actions into `ValidatedTurn`s and calls `Writer.commit_turn` (`graph/writer.py:131`). `Writer._commit`
(`:154`) applies the guards in a fixed order inside one transaction: replay check
(`write_query("G1_replay_check")`, `:164`), graph-version guard (`G3`/`G4`, `:172`), per-agent lease
guard (`L1_guard_lease`, `:193`) for agent-scoped turns, then one static template per action kind from
`TEMPLATE_BY_KIND` (`:35`). Templates live in `src/socius_engine/graph/cypher/write/` and are loaded
verbatim by `src/socius_engine/graph/queries.py` (`WRITE_QUERIES` `:47`, `write_query` `:64`) — no
inline Cypher. `Writer.seal_tick` (`:144`) advances the tick cursor via `L5_seal_tick`.

**Dispatch** — `ActionExecutor` (`orchestrator/executor.py:41`) maps committed `DispatchCommand`s to
adapter commands; the adapter applies them (`apply_actions`, `simulation/adapter.py:158`) and gets
`on_tick_end` (`:164`). The tick ends with a `TickReport` (`domain/decision.py:532`) whose
`deterministic_digest()` (`:604`) hashes replay state only (wall clock, stage timings, conflicts and
the `diagnostics` sub-model are excluded by construction); seeds come from
`derive_seed(session_seed, tick)` (`simulation/rng.py:29`).

## Running the fast suites

```bash
make bootstrap     # idempotent: sync runtime/venv, create .env from .env.example if absent
make doctor        # OK/MISSING lines with the fix; exit nonzero only on required misses
make test-fast     # unit + contract + e2e — no Docker, no Neo4j
make test-full     # + integration + concurrency (testcontainers) + workflow/prompt/sandbox script tests
make lint
make typecheck
make audit
```

- `.venv` is per-worktree; the bundled runtime lives under `.runtime/bin/uv` and the Makefile detects
  it automatically. `uv run …` works the same way when you prefer it directly.
- `make test` is the older unit + integration + contract target; `make test-fast` is the Docker-free
  one. Full prerequisites (Docker, Node) are listed in [`guides/RUN_GUIDE.md`](guides/RUN_GUIDE.md).

## Good first changes

Small, honest, test-shaped starters (run `make test-fast` after each):

1. **A pure domain rule test.** Pick a rule in `src/socius_engine/domain/` (e.g. the task FSM in
   `domain/task_fsm.py` or the condition DSL in `domain/conditions.py`) and pin it in `tests/unit/`
   with a table-driven test.
2. **A refusal-message test.** Add a case to `tests/unit/test_validators.py` that pins a typed
   `ErrorCode` and its repair hint for a malformed proposal.
3. **A CLI smoke test.** `socius` commands live in `src/socius_engine/cli/commands/`; add a
   `CliRunner` smoke test next to the existing `tests/unit/test_d37_cli.py`.
4. **Pick a `candidate` row in [`engineering/TECH_DEBT.md`](engineering/TECH_DEBT.md)** and ask the
   architect first — that register is cleaner-owned; do not delete code on your own initiative.
5. **Write a cookbook example.** If you followed one of the [`cookbooks/`](cookbooks/ADD_AN_ACTION.md)
   pages and hit a gap, tighten the page (docs-only, no behaviour change).
6. **A context-builder truncation test.** Add a budget assertion in
   `tests/unit/test_context_builder.py` proving which section is dropped first.
