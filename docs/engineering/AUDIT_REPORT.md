# AUDIT_REPORT

Gate: D53
Commit: b103bf317b16e0e10b5a4125a379dd3a1a34d486
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 108 — independent feature audit of **D53** (embedding API and adapter loading, with riders
> P1-expanded packaging, P4-trimmed worker-only compose and P6a DB user split) on
> `feature/d53-embedding-api`. Contract read from `main` (`docs/engineering/TASKS.md`: `Gate: D53`,
> `Lifecycle: feature`, `Worktree: .worktrees/d53-embedding-api`,
> `Branch: feature/d53-embedding-api`), resolved with `automation/workflow/gate-root.sh --status`.
> All evidence was read and all commands were run in the recorded worktree; `main`'s older
> `AUDIT_REPORT.md` was not audited.
>
> Audited branch tip `b103bf317b16e0e10b5a4125a379dd3a1a34d486` (implementation commit
> `0b1a2f6ee322cf6b2b066df223ae145f3cfa4c15` + mock re-stamp/AUDIT_ANSWERS evidence commit).
> `main` is `db9a756a469e8ee5d977692152028be3fd26c878` and is an ancestor of HEAD. Read-only audit:
> only this report was written and committed; no source, tests, benchmarks, world, automation,
> tools, Makefile, DOCX, README, TASKS, BACKLOG or AUDIT_ANSWERS was edited; nothing was merged or
> pushed.

---

## Verdict
PASS

## Tree audited

| Field | Value |
|---|---|
| Worktree | `/Users/marcinnisio/Repos/socius-engine/.worktrees/d53-embedding-api` (matches `TASKS.md`) |
| Branch | `feature/d53-embedding-api` (matches `TASKS.md`) |
| Audited HEAD | `b103bf317b16e0e10b5a4125a379dd3a1a34d486` |
| Implementation commit | `0b1a2f6ee322cf6b2b066df223ae145f3cfa4c15` |
| `main` | `db9a756a469e8ee5d977692152028be3fd26c878`; `git merge-base --is-ancestor main HEAD` `rc=0` |
| Worktree state | clean (`git status --porcelain` empty) before and after audit commands |

```text
$ automation/workflow/gate-root.sh --status
Gate: D53
Lifecycle: feature
Branch: feature/d53-embedding-api
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d53-embedding-api
HEAD: b103bf3
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d53-embedding-api (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)
```

Branch diff `git diff --name-status main...HEAD` is 48 files: new public API/module
(`api/{__init__,adapter_loading,engine,mock,worker}.py`), graph resources/provisioning and role
wiring, packaging (`LICENSE`, `py.typed`, `pyproject.toml`, `uv.lock`), compose/Makefile/env,
simulation protocol additions, tests (new D53 files + D37 role-seam updates + baseliner import
guard), the manifest pair, re-stamped benchmark summaries and `docs/engineering/API.md` +
`AUDIT_ANSWERS.md`. `automation/workflow/check-role-scope.sh implementer main` → `OK`. No
`TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis/**`, DOCX, prompt/schema/world or D54+ path
changed.

## Evidence

| Task | Verdict | Evidence |
|---|---|---|
| **Worktree / contract resolution** | PASS | `automation/workflow/gate-root.sh --status` → `Gate: D53`, `Lifecycle: feature`, correct branch/worktree, `Contains main: yes`, `Clean: yes`. `git merge-base --is-ancestor main HEAD` `rc=0`; `main` = `db9a756`, HEAD = `b103bf3`. No waiver, no `Worktree: none`, no `Lifecycle: merged`. |
| **A1 / D53-T1 — public `api/` + reference host loop + parity** | PASS | `src/socius_engine/api/__init__.py:1-115` pins the documented `__all__` surface (engine construction, `run_tick`, reports/commands/world commands, adapter registration/inspection, protocol/report types); `api/engine.py:1-52` documents the reference loop, `:111-155` delegates/records every `WorldCommand` passed to `apply_actions`, `:181-339` exposes `reports`/`commands`/`world_commands`/`run_tick`/`run`/`inspect_adapter`, `:341-506` wires the same `TickEngine`/`GraphRepository`/`Writer`/gatekeeper/turn pipeline/adapter seam as `socius run`, `:556+` exposes `run_reference_host_loop`. Unit `tests/unit/test_d53_api_adapters.py::test_public_api_pins_documented_exports`; integration `tests/integration/test_d53_api_parity.py::test_api_reference_host_loop_matches_socius_run_mock_digest` (11-tick CLI vs API trace `recorded_digest` equality) and `::test_api_drives_run_tick_and_reads_reports_and_world_commands` (tick order, report/command/world-command equality, final `COMMIT`). Verified `1172 passed` unit/contract/e2e and `169 passed` integration. |
| **A2 / D53-T2 — adapter loading + protocol handshake** | PASS | `simulation/adapter.py:41` `ADAPTER_PROTOCOL_VERSION = "1.0"`, `:95` `AdapterCapabilities.protocol_version`, `:105-115` typed `AdapterProtocolError`/`AdapterProtocolVersionMismatch(expected, actual)`; `api/adapter_loading.py:50` `ENTRY_POINT_GROUP = "socius_engine.adapters"`, `:80-97` registry, `:155-175` `available_adapters`, `:178-203` protocol/capabilities validation, `:300-369` resolution order (`module:Class` path → registered → entry point → built-ins, no silent fallback), `:371-402` `load_adapter`/`inspect_adapter`; `cli/commands/run.py:16,71-74` loads via the shared loader and exits non-zero with the typed expected/actual message. Tests `tests/unit/test_d53_api_adapters.py::test_builtin_adapters_resolve_and_inspect`, `::test_protocol_handshake_refuses_mismatch_with_typed_error`, `::test_validate_adapter_rejects_non_protocol_object`, `::test_module_class_path_loads_and_reports_clear_errors`, `::test_in_process_registry_register_inspect_unregister`, `::test_entry_point_group_resolution_precedes_builtins`, `::test_cli_refuses_unknown_and_mismatched_adapter_paths`; integration `::test_test_defined_adapter_loads_by_path_and_runs_a_tick` (host module outside `src/` loaded by both API and `socius run --adapter` and committing a tick). |
| **A3 — existing CLI/digest behaviour unchanged** | PASS | Diff touches no prompt/schema/dispatcher or `TickReport.deterministic_digest()` contract; `api/mock.py` is the byte-equivalent move of the former CLI `AgentMockInference`; `run.py` keeps the same wiring/session id/trace/printing and only swaps adapter resolution and the role connection seam. Full unit suite (`1172 passed`) includes `tests/unit/test_d37_cli.py` and `tests/unit/test_batching.py`; integration includes `tests/integration/test_d37_cli_parity.py` (`169 passed`) and the new D53 11-tick API/CLI digest parity test. The baseline import guard update (`tests/unit/test_baselines.py`) only stops matching the required entry-point group string as an import, while still rejecting actual `socius_engine.adapters`/relative imports. |
| **A4 / D53-T3 — packaging rider P1** | PASS | `LICENSE` (MIT, matching `pyproject.toml:7`), empty `src/socius_engine/py.typed`, `pyproject.toml` project URLs, `dev` optional extra mirroring the PEP 735 `dev` group with unchanged core dependencies, wheel force-include of `migrations` + `world/demo_v1.json`, sdist restricted to source/data (`pyproject.toml:44-88`); `graph/resources.py:1-63` resolves package data through `importlib.resources` with checkout fallback, used at `graph/migrations.py:21`, `cli/commands/common.py:46`, `orchestrator/tick_engine.py:88`, `orchestrator/intent_rules.py:20`. Makefile `typecheck` and CI typecheck run `mypy --strict src/socius_engine` (whole package, all 87 files). Tests `tests/unit/test_d53_packaging.py::test_p1_packaging_files_metadata_and_extras`, `::test_p1_resource_paths_resolve_consistently`, `::test_makefile_typecheck_widened_and_viewer_points_at_trace_viewer`; integration `tests/integration/test_d53_packaging.py::test_wheel_and_sdist_contents_and_clean_venv_quickstart` (offline wheel+sdist build, wheel/sdist contents, clean venv with locked runtime deps only, installed wheel mock quickstart to committed ticks and installed console script). Verified `mypy --strict src/socius_engine` → `Success: no issues found in 87 source files`. |
| **A5 / D53-T4 (R2) — worker-only compose profile** | PASS | `docker-compose.yml:84-126` adds only `worker` under `profiles: ["app"]` (depends on healthy `neo4j`, role credentials, isolated `UV_PROJECT_ENVIRONMENT`, atomic ready-file healthcheck, `stop_grace_period: 15s`, `restart: unless-stopped`, no server/UI); `api/worker.py:28-183` atomically writes readiness after the first tick, installs cross-platform SIGTERM/SIGINT handlers, finishes/closes cleanly and removes the readiness file; `Makefile:55` points `viewer` at `tools/watch_trace.py` and adds `build`; `.env.example:1-14` includes the four role variables. `docker compose --profile app config` exited 0 and rendered only `neo4j` + `worker` (no server/UI). Tests `tests/unit/test_d53_packaging.py::test_p4_compose_app_profile_is_worker_only_with_healthcheck_and_shutdown`, `::test_p4_worker_only_app_profile_has_no_external_server_dependency`, `::test_env_example_completeness_matches_settings`, `tests/unit/test_d53_api_adapters.py::test_worker_writes_ready_file_and_stops_after_max_ticks`; auditor also smoke-tested SIGTERM delivery → clean exit `rc=0`, engine closed, readiness file removed. |
| **A6 / D53-T4 (R3) — DB user split** | PASS | `graph/provisioning.py:1-115` idempotently creates/updates `socius_ro`/`socius_rw` and attempts `GRANT ROLE reader/editor`, gracefully ignoring the unsupported command on Neo4j 5.26 Community; `graph/connection.py:88-140` `open_role_connections` wires `GraphRepository` to `socius_ro` with `READ_ACCESS` and `Writer` to `socius_rw` with `WRITE_ACCESS`; `graph/repository.py:1-10,30-32` also pins its own `_session()` to `READ_ACCESS`; product wiring updated in `api/engine.py:383-400`, `cli/commands/run.py:87-97`, `cli/commands/bench.py:280-370`, `cli/commands/consistency.py:40-50`, init provisioning in `cli/commands/common.py:115-125`; the four docstrings are truthful (`graph/__init__.py:1-6`, `graph/connection.py:1-9`, `graph/repository.py:1-10`, `domain/invariants.py` INV-07) and `run_admin_query` remains the one documented admin/maintenance path (`graph/maintenance.py:38-62`). Integration `tests/integration/test_d53_db_roles.py::test_ro_user_cannot_write_and_rw_user_can_against_real_neo4j` (double provisioning, reader `AccessMode` refusal, `GraphRepository._session()` refusal even on writer driver, writer MERGE/DELETE, admin query path). |
| **A7 — manifest pair + V6 eligibility + mock re-stamp** | PASS | `benchmarks/results/external/ab-d53-manifests/base.json` and `new.json` are byte-identical (`sha256 4cac7b21…2222`); regenerated the manifest from the audited tree with `tools/prompt_manifest.py manifest --s2` and it matched `new.json` byte-for-byte; regenerated eligibility matched committed `eligibility.json` byte-for-byte (`hashes_equal: true`, `changed_hashes: []`, `digest_changed: false`, `dispatch_changed: false`, `activation_count: 1`, `pair_required: false`, `verdict: mock_restamp`, no provider pair required by the gate contract). Mock summaries: 30/30 main rows and 40/40 ablation rows stamped `0b1a2f6…`, `dirty=False`; independent CSV comparison against `main` shows only `commit` and `wall_s` changed, all behavioural/consistency/activation/degraded columns identical. `make audit` reports both bench rows as valid (`INFO bench stamped 0b1a2f6…; only docs/artefacts changed since …`). |
| **A8 — honest reading / limitations** | PASS | `AUDIT_ANSWERS.md` A8 correctly states no prompt/schema/digest/dispatch claim and no provider pair, and discloses the Neo4j 5.26 Community RBAC limitation (enforcement there is distinct credentials + `READ_ACCESS`, role grants only on Enterprise). No unsupported behaviour or improvement claim found. |
| **A9 / D53-T5 — no regression** | PASS | Commands below: `ruff check .` clean; `ruff format --check .` `241 files already formatted`; strict `mypy` `Success: no issues found in 87 source files`; unit/contract/e2e **1172 passed**; real-Neo4j integration **169 passed**; concurrency **6 passed**; `make audit` `0 fail, 1 warn, 9 info` (`rc=0`), the single WARN being the documented TD-010 DOCX checkout-mtime artefact (the same read-only `tools/audit_repo.py` on `main` reports `0 fail, 0 warn, 8 info`). `git diff --check` clean. |
| **A10 — scope boundary** | PASS | `git diff --name-only main...HEAD` over forbidden paths (`TASKS.md`, `BACKLOG.md`, `README.md`, `docs/thesis`, `*.docx`, `tools`, `automation`) is empty; `check-role-scope.sh implementer main` is `OK`. Companion edits outside the narrow `ImplementerWrite` list (`config/settings.py` role fields, `domain/invariants.py` mandated docstring, `simulation/__init__.py` re-exports, `py.typed`, `uv.lock` dev-extra metadata, `.github/workflows/ci.yml` widened mypy line) are necessary and all disclosed in A10. No prompt/schema/world behaviour change and no D54+ feature (no ingress, adapter-failure semantics, tick budget, interactive profile, scale mode, clock granularity, multi-client/participant or geometry). |

### Commands run in the recorded worktree (`.worktrees/d53-embedding-api`)

| Command | Output |
|---|---|
| `automation/workflow/gate-root.sh --status` | `Gate: D53`, `Lifecycle: feature`, `Branch: feature/d53-embedding-api`, worktree matches, `Contains main: yes`, `Clean: yes` |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `241 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d53-audit-mypy .venv/bin/mypy --strict src/socius_engine` | `Success: no issues found in 87 source files` (`rc=0`) |
| `UV_CACHE_DIR=$PWD/.venv/.cache/uv make lint` | ruff check + format clean (`rc=0`) |
| `UV_CACHE_DIR=$PWD/.venv/.cache/uv make typecheck` | `Success: no issues found in 87 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider` | `1172 passed in 4.12s` (`rc=0`) |
| `PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider` | `169 passed in 19.35s` (`rc=0`) |
| `PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/concurrency -q -o addopts="" -p no:cacheprovider` | `6 passed in 4.42s` (`rc=0`) |
| `UV_CACHE_DIR=$PWD/.venv/.cache/uv make audit` | `audit: 0 fail, 1 warn, 9 info` (`rc=0`); WARN = TD-010 DOCX checkout-mtime artefact; both bench rows INFO valid |
| same `.venv/bin/python tools/audit_repo.py` on `main` | `audit: 0 fail, 0 warn, 8 info` (`rc=0`) — confirms DOCX WARN is checkout-mtime only |
| `.venv/bin/python tools/prompt_manifest.py manifest --s2 --out /tmp/d53-audit-new-manifest.json` | `diff` vs committed `ab-d53-manifests/new.json` empty (`MANIFEST_MATCH`) |
| `.venv/bin/python tools/prompt_manifest.py eligibility --base …/base.json --new /tmp/d53-audit-new-manifest.json --activation-count 1 --out /tmp/d53-audit-eligibility.json` | `diff` vs committed `eligibility.json` empty (`ELIGIBILITY_MATCH`) |
| `.venv/bin/python` CSV diff vs `main` | main 30 rows / ablations 40 rows; changed columns `['commit','wall_s']`; stamped `0b1a2f6…`, `dirty=False` |
| `docker compose --profile app config` | `rc=0`; rendered services only `neo4j` + `worker` (healthcheck, `stop_grace_period: 15s`, worker command) |
| auditor worker SIGTERM smoke run | `rc 0 ticks 3 closed True ready_exists False` |
| `git diff --check` | clean (`rc=0`) |
| `bash automation/workflow/check-role-scope.sh implementer main` | `check-role-scope: OK (implementer, base=main)` (`rc=0`) |

Environment note: integration and concurrency used the host loopback test Neo4j on
`bolt://127.0.0.1:7688` via the environment-only `/private/tmp/d70-shim`, run sequentially; no
repo file, test or container identifier was changed for the audit. The packaging integration test
reads the repo's default read-only shared uv cache (it copies it when needed); an auditor trial
that forced the tiny local `.venv/.cache/uv` lacked `hatchling` and failed only for that cache
reason — the default-environment run above is the valid result.

## Blockers

None.

## Required remediation for this gate

None.

Non-blocking observations for the record:

- The Neo4j 5.26 Community container has no RBAC, so `GRANT ROLE` is unsupported there; the
  read-only guarantee is enforced by distinct `socius_ro` credentials plus `READ_ACCESS` (also
  pinned inside `GraphRepository._session`), with Enterprise role grants applied on top. This is
  correctly disclosed in A6/A8 and `docs/engineering/API.md`.
- The committed worker test covers readiness publication/cleanup and clean close on the
  max-ticks path; the SIGTERM/SIGINT handler is additionally covered by static compose
  `stop_grace_period` assertions and the auditor's smoke run above rather than a dedicated
  committed unit test (no gate requirement is unmet).
- `.env.example` and `docs/guides/RUN_GUIDE.md` still carry single-user narrative in places
  outside this gate's write scope; README remains architect-owned housekeeping.
