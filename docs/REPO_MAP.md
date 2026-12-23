# Repository map

One page for "where does this live and is it source, tooling, or generated state?" (module layout
after the D63 tick/turn split).

## Areas

| Area | Path | Contains | Generated? |
|---|---|---|---|
| Product code | `src/socius_engine/` | runtime library: domain, graph, orchestrator, inference, simulation, api, adapters, testing, cli, config, telemetry | no |
| Product data | `migrations/`, `world/` | Cypher schema DDL (`V001`–`V008`, immutable checksums) and deterministic world fixtures (`world/demo_v1.json`) | no |
| Product tests | `tests/` | pytest suite (`unit`, `contract`, `integration`, `concurrency`, `e2e`) + fixtures | no |
| Benchmark code | `benchmarks/harness/` | benchmark/evidence/external-pilot scripts and metrics helpers | no |
| Benchmark artifacts | `benchmarks/results/`, `benchmarks/evidence/`, `benchmarks/scale.json` | tracked results, traces and stamps cited by the thesis | mostly generated, tracked |
| Deterministic repo tools | `tools/` | `audit_repo.py`, `doctor.py`, `gate_status.py`, `prompt_manifest.py`, `watch_trace.py`, `pages_to_docx.py` | no |
| Agent/workflow automation | `automation/workflow/` | `role.sh`, `run-role.sh`, `gate-loop.sh`, `gate-supervisor.mjs`, `gate-state.mjs`, `approvals.mjs`, `notify.mjs`, `gate-root.sh`, `merge-gate.sh`, `preflight.sh`, `worktree.sh`, `check-role-scope.sh`, `prepare-worktree-sandbox.py`, `sandbox-config.mjs`, `update-vscode-worktree.py`, `_common.sh` | no |
| Workflow runtime setup | `automation/runtime/` | `use-runtime.sh`, `build-notifier-app.sh` | no |
| Workflow tests | `automation/tests/` | `test-workflow.sh`, `test-prompt-consistency.mjs`, `test-sandbox.ts` | no |
| Pi configuration | `.pi/` | Pi-discovered `extensions/` (incl. `gate-watch.ts`), `agents/` (incl. `src-surveyor.md`), `prompts/`; role prompts in `roles/`; assets | no |
| Engineering docs/state | `docs/engineering/` | blackboard (`TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `AUDIT_ANSWERS.md`, `TECH_DEBT.md`, `PROMPT_FIXES.md`, `CLEANUP_ANSWERS.md`), `ARCHITECTURE.md` (+ `architecture/` appendices A–D), `WORKFLOW.md`, `AUTONOMY_PLAN.md`, `DECISIONS.md`, `SRC_SURVEY.md`, `API.md`, `README.md`, `archive/` | mostly no |
| Project docs | `docs/` | `README.md`, `ONBOARDING.md`, `CONTRIBUTING.md`, `SECURITY.md`, `REPO_MAP.md`, `cookbooks/` (3 how-to pages), `guides/RUN_GUIDE.md` | no |
| Thesis | `docs/thesis/` | thesis sources, notes and generated DOCX | mixed |
| CI/config | `.github/workflows/`, `.vscode/`, `Makefile`, `pyproject.toml`, `uv.lock`, `docker-compose.yml` | automation entrypoints and toolchain config | no |
| Local runtime state | `.runtime/`, `.venv/`, `.worktrees/`, `traces/`, `models/`, `scenarios/generated/` | caches, virtualenvs, active worktrees, run traces and local models | **gitignored** |

## `src/socius_engine/` packages

| Package | Modules (selection) | Role |
|---|---|---|
| `domain/` | `actions.py`, `decision.py`, `models.py`, `prompts_pl.py`, `day_clock.py`, `character.py`, `questions.py`, `settlement.py`, `predicates.py`, `ontology.py`, `writes.py`, `errors.py`, `invariants.py`, `diagnostics.py`, `conditions.py`, `intent.py`, `routine.py`, `task_fsm.py` | Pydantic contracts, the action union, prompts, invariants — zero I/O |
| `graph/` | `writer.py`, `repository.py`, `retriever.py`, `queries.py`, `budget.py`, `serializer.py`, `snapshot.py`, `seed.py`, `migrations.py`, `maintenance.py`, `connection.py`, `provisioning.py`, `dialect.py`, `cypher/{read,write,checks}/` | Neo4j LPG SSoT: static Cypher registry, the single write path, retrieval + budget |
| `orchestrator/` | `tick_engine.py` + `tick_turns.py`, `tick_arrivals.py`, `tick_ingress.py`, `tick_player.py`, `tick_world.py`, `tick_prompts.py`, `tick_lifecycle.py`, `tick_base.py`, `tick_helpers.py`, `tick_constants.py`; `turn.py` + `turn_envelope.py`, `turn_repair.py`, `turn_player.py`, `turn_models.py`, `turn_constants.py`, `prompt_assembly.py`; `context_builder.py`, `validators.py`, `gatekeeper.py`, `executor.py`, `activation.py`, `batching.py`, `synthesizer.py`, `consistency.py`, `event_queue.py`, `conflict_suite.py`, `intent_rules.py` | deterministic core: tick stages, turns, validation, commit, dispatch, S2 |
| `inference/` | `client.py`, `capabilities.py`, `grammar.py`, `mock.py`, `factory.py`, `errors.py` | HTTP-only model client, capability probe, mock backend |
| `simulation/` | `adapter.py`, `scripted.py`, `scripted_inference.py`, `worldgen.py`, `coordinates.py`, `rng.py` | adapter seam (`BaseEnvironmentAdapter`), reference adapters, seeds |
| `api/` | `engine.py`, `session.py`, `binding.py`, `driver_lock.py`, `adapter_loading.py`, `view.py`, `mock.py`, `worker.py` | embedding API: driver loop, sessions, cursors, writer lock |
| `adapters/` | `baselines.py` | shipped adapter entry points |
| `testing/` | `conformance.py`, `quickstart.py`, `skeleton.py` | conformance kit for adapter authors |
| `cli/` | `main.py`, `commands/` | `socius` command surface |
| `config/` | `settings.py` | `Settings` and validated knobs |
| `telemetry/` | `timing.py`, `tracing.py` | timing and trace writing |

## `tests/`

| Path | What |
|---|---|
| `tests/unit/` | fast units: domain rules, validators, context builder, gatekeeper/writer units, audit-tool tests, plus the D64 property suites, committed client cassettes and the coverage-ratchet test |
| `tests/contract/test_adapter_contract.py` | the `BaseEnvironmentAdapter` contract |
| `tests/e2e/test_determinism.py` | end-to-end determinism with the `NullAdapter` (no Neo4j) |
| `tests/integration/` | Neo4j-backed tests (testcontainers): writer, retrieval, migrations, consistency, per-gate features |
| `tests/concurrency/test_conflict_suite.py` | the race/conflict suite |
| `tests/fixtures/` | committed fixtures (e.g. the D64 cassette directory `tests/fixtures/d64/`) |
| `tests/coverage_baseline.json`, `tests/coverage_ratchet.py` | coverage ratchet baseline and checker (`make coverage-ratchet`) |
| `tests/helpers.py` | shared test helpers (incl. the bare-ticket comment guard) |

## Rules of thumb

- Product code never imports from `benchmarks/harness/`, `automation/`, or `tools/`.
- Benchmark harness code is `benchmarks/harness/`; benchmark results/evidence are `benchmarks/results/` and
  `benchmarks/evidence/`. Do not hand-edit tracked result artefacts.
- Workflow orchestration lives in `automation/`; `.pi/extensions`, `.pi/agents`, and `.pi/prompts` remain where
  Pi auto-discovers them.
- Canonical state files stay flat in `docs/engineering/`; historical audit/archive records may refer to the
  pre-restructure paths (`scripts/`, `bench/`).
- Generated/local state belongs under ignored paths; never commit `.runtime/`, `.venv/`, `.worktrees/`,
  `traces/`, `models/`, or `scenarios/generated/`.
- Static Cypher only: query text lives in `src/socius_engine/graph/cypher/` and is loaded verbatim by
  `graph/queries.py`; nothing from model output is ever interpolated.

## Entrypoints

- Human-facing role session: `automation/workflow/role.sh architect`
- Background gate loop: `node automation/workflow/gate-supervisor.mjs start` (status/events/pause/resume/stop)
- Manual/debug gate loop: `automation/workflow/gate-loop.sh`
- Approval queue: `node automation/workflow/approvals.mjs list --status pending`
- Preflight (strict autonomy): `automation/workflow/preflight.sh --autonomy`
- Workflow self-test: `make test-workflow` (`bash automation/tests/test-workflow.sh`)
- README gate-status block: `python tools/gate_status.py --print` (or `uv run python tools/gate_status.py --print`; `--check` fails on a stale block)
- Local dev loop: `make bootstrap`, `make doctor`, `make test-fast`, `make test-full`
- Product checks: `make test`, `make lint`, `make typecheck`, `make audit`
