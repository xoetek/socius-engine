# Repository map

One page for "where does this live and is it source, tooling, or generated state?"

| Area | Path | Contains | Generated? |
|---|---|---|---|
| Product code | `src/socius_engine/` | runtime library, domain/graph/orchestrator/inference/simulation/CLI | no |
| Product data | `migrations/`, `world/` | Cypher schema DDL and deterministic world fixtures | no |
| Product tests | `tests/` | pytest suite (`unit`, `contract`, `integration`, `concurrency`, `e2e`) | no |
| Benchmark code | `benchmarks/harness/` | benchmark/evidence/external-pilot scripts and metrics helpers | no |
| Benchmark artifacts | `benchmarks/results/`, `benchmarks/evidence/`, `benchmarks/scale.json` | tracked results, traces and stamps cited by the thesis | mostly generated, tracked |
| Deterministic repo tools | `tools/` | `audit_repo.py`, `docker_tcp_relay.py`, `pages_to_docx.py`, `watch_trace.py` | no |
| Agent/workflow automation | `automation/workflow/` | `role.sh`, `run-role.sh`, `gate-loop.sh`, `gate-supervisor.mjs`, `gate-state.mjs`, `approvals.mjs`, `notify.mjs`, `gate-root.sh`, `merge-gate.sh`, `preflight.sh`, `worktree.sh`, `check-role-scope.sh`, `_common.sh` | no |
| Workflow runtime setup | `automation/runtime/` | `use-runtime.sh`, `build-notifier-app.sh` | no |
| Workflow tests | `automation/tests/` | `test-workflow.sh` (throwaway-repo conductor test) | no |
| Pi configuration | `.pi/` | Pi-discovered `extensions/` (incl. `gate-watch.ts`), `agents/`, `prompts/`; role prompts in `roles/`; assets | no |
| Engineering docs/state | `docs/engineering/` | canonical blackboard (`TASKS`, `BACKLOG`, `AUDIT_*`, `TECH_DEBT`, `WORKFLOW`, `AUTONOMY_PLAN`) and architecture references | mostly no |
| Thesis | `docs/thesis/` | thesis sources, notes and generated DOCX | mixed |
| Guides | `docs/guides/` | run/build guide | no |
| CI/config | `.github/workflows/`, `.vscode/`, `Makefile`, `pyproject.toml`, `uv.lock`, `docker-compose.yml` | automation entrypoints and toolchain config | no |
| Local runtime state | `.runtime/`, `.venv/`, `.worktrees/`, `traces/`, `models/`, `scenarios/generated/` | caches, virtualenvs, active worktrees, run traces and local models | **gitignored** |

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

## Entrypoints

- Human-facing role session: `automation/workflow/role.sh architect`
- Background gate loop: `node automation/workflow/gate-supervisor.mjs start` (status/events/pause/resume/stop)
- Manual/debug gate loop: `automation/workflow/gate-loop.sh`
- Approval queue: `node automation/workflow/approvals.mjs list --status pending`
- Preflight (strict autonomy): `automation/workflow/preflight.sh --autonomy`
- Workflow self-test: `make test-workflow` (`bash automation/tests/test-workflow.sh`)
- Product checks: `make test`, `make lint`, `make typecheck`, `make audit`
