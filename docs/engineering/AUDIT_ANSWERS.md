# AUDIT_ANSWERS

Gate: D53
Round: D53-R1
Status: READY_FOR_AUDIT

Worktree: `.worktrees/d53-embedding-api`
Branch: `feature/d53-embedding-api`
Implementation commit: `0b1a2f6ee322cf6b2b066df223ae145f3cfa4c15` (`D53: embedding API, adapter loading, packaging, worker compose profile and DB role split`)
Branch base / `main` at gate open and before final runs: `db9a756a469e8ee5d977692152028be3fd26c878`; `git merge main` -> `Already up to date.`
Evidence/results commit: the branch tip containing this file, the re-stamped mock summaries and the D53 manifest pair

Subagents used (routing table, `agentScope="both"`, `confirmProjectAgents=false`):
- **impl-simulation** — `simulation/adapter.py` + `simulation/__init__.py` re-export (`ADAPTER_PROTOCOL_VERSION`, `AdapterCapabilities.protocol_version`, typed protocol errors).
- **impl-graph** — `graph/resources.py`, `graph/provisioning.py`, `graph/migrations.py`, `graph/connection.py` (`RoleConnections`/`open_role_connections`/`READ_ACCESS`), `graph/__init__.py`, `graph/repository.py`, `graph/maintenance.py`, `domain/invariants.py`.
- **impl-tooling** — `pyproject.toml`, `LICENSE`, `src/socius_engine/py.typed`, `Makefile`, `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml` typecheck line.
- **impl-inference** — `config/settings.py` role-user fields (`neo4j_read_user/password`, `neo4j_write_user/password`).
- **impl-orchestrator** — `api/` package (`__init__`, `adapter_loading`, `engine`, `mock`, `worker`), CLI wiring (`run`, `common`, `consistency`, `conflict_test`, `bench`), `orchestrator/{tick_engine,intent_rules}.py` resource paths.
The lead reviewed the diff, wrote the D53 unit/integration tests, updated the two pre-existing CLI tests for the role-connection seam, fixed the baseline import guard, ran the manifest pair/eligibility and mock re-stamp, and wrote this evidence file. No built-in `worker` or `tester` was used.

Environment notes (transparent):
- Runtime: worktree `.venv` (CPython 3.11.17); ruff/mypy/pytest/`make audit` run from the worktree. `make audit` used the worktree `.venv/.cache/uv`; `uv.lock` was updated to record the new `dev` optional extra so `uv run` does not attempt an offline re-lock.
- Integration/concurrency used the repo's standard `neo4j_container`/`seeded` fixtures with the environment-only `/private/tmp/d70-shim/testcontainers/neo4j.py` shim pointing at the allowed loopback container `bolt://127.0.0.1:7688` (`neo4j`/`testpass`, Neo4j 5.26 Community), as in previous gates. The container was cleared between suites; no repo file was changed for the shim.
- Worktree `make audit` reports the documented TD-010 DOCX checkout-mtime `WARN`; the same `tools/audit_repo.py` on `main` reports `0 fail, 0 warn, 8 info` (checkout artefact only).
- `uv.lock`, `.github/workflows/ci.yml`, `src/socius_engine/config/settings.py`, `src/socius_engine/domain/invariants.py`, `src/socius_engine/simulation/__init__.py` and `src/socius_engine/py.typed` are necessary companion edits outside the task's `ImplementerWrite` list; they are disclosed in A10.

---

## A1 — `api/` exports + reference host loop + mock-digest parity with `socius run`

**Claim.** `socius_engine.api` is no longer an empty package: it pins a documented `__all__` surface (construct engine, drive `run_tick`/`run`, read `reports`/`commands`/`world_commands`, register/inspect adapters, contract/report types) and documents a reference host-loop example in the package and `api/engine.py` docstrings. `SociusEngine` is a facade over the existing `TickEngine`/`GraphRepository`/`Writer`/gatekeeper/turn pipeline/adapter seam: `create_engine` wires the same reader/writer connections, mock inference (`AgentMockInference` moved to `api/mock.py` with byte-identical behaviour), batcher, optional System 2 and trace path as `socius run`; `_RecordingAdapter` delegates the full adapter protocol and records the exact `WorldCommand`s passed to `apply_actions`. `run_reference_host_loop` drives the engine tick by tick through `SociusEngine.run_tick`. The integration parity test runs `socius run --mock` and `run_reference_host_loop` from the same seeded demo world, seed 42, 11 ticks and batch size 16, and the per-tick `deterministic_digest()`/recorded digests are identical.

**Where.** `src/socius_engine/api/__init__.py:1-115` (documentation + `__all__`), `src/socius_engine/api/engine.py:1-52` (docstring reference loop), `:111-155` (`_RecordingAdapter`), `:181-339` (`SociusEngine` properties/`run_tick`/`run`/`inspect_adapter`/`close`), `:341-506` (`create_engine`), `:509-554` (`seed_world`), `:556+` (`run_reference_host_loop`), `src/socius_engine/api/mock.py:18` (`AgentMockInference`). Tests: `tests/unit/test_d53_api_adapters.py::test_public_api_pins_documented_exports`; integration `tests/integration/test_d53_api_parity.py::test_api_reference_host_loop_matches_socius_run_mock_digest`, `::test_api_drives_run_tick_and_reads_reports_and_world_commands`.

**Command + output.**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit/test_d53_api_adapters.py tests/unit/test_d53_packaging.py -q -o addopts="" -p no:cacheprovider
15 passed in 0.10s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration/test_d53_api_parity.py tests/integration/test_d53_db_roles.py tests/integration/test_d53_packaging.py -q -o addopts="" -p no:cacheprovider
5 passed in 4.57s
```
The parity test asserts exact equality of all 11 CLI trace `recorded_digest` values with the API reports and the API trace file; the tick-driving test asserts `next_tick`, reports length/order, `engine.commands == tuple(report.commands)` and `engine.world_commands` matching every dispatch (`tick`/`agent_id`/`idempotency_key`), with the final report status `COMMIT`.

---

## A2 — Adapter loading (`--adapter module:Class`, entry point group, resolution order) + protocol handshake + typed refusals

**Claim.** `simulation/adapter.py` declares `ADAPTER_PROTOCOL_VERSION = "1.0"`, adds `protocol_version` to the existing `AdapterCapabilities` handshake, and defines typed `AdapterProtocolError` / `AdapterProtocolVersionMismatch(expected, actual)` with the message `adapter protocol version mismatch: expected X, got Y`. `api/adapter_loading.py` resolves adapters in the documented order: explicit non-string instance/factory → `module:Class` path (importable without editing `src/`, dotted attribute supported) → in-process registration → entry point group `socius_engine.adapters` → built-ins `scripted`/`null`; unknown/bad-import/bad-class/non-protocol/construction failures raise `AdapterLoadError` with no silent fallback, and a version mismatch raises `AdapterProtocolVersionMismatch`. `socius run --adapter` uses the same loader and exits non-zero with the expected/actual message. `register_adapter`/`unregister_adapter`/`available_adapters`/`inspect_adapter` expose registration and inspection; entry points precede built-ins (tested with an entry point named `scripted`).

**Where.** `src/socius_engine/simulation/adapter.py:41` (`ADAPTER_PROTOCOL_VERSION`), `:95` (`AdapterCapabilities.protocol_version`), `:105-115` (typed protocol errors), `src/socius_engine/api/adapter_loading.py:50` (`ENTRY_POINT_GROUP`), `:60` (`AdapterLoadError`), `:80-97` (registry), `:155-175` (`available_adapters`), `:178-203` (`validate_adapter` handshake), `:300-369` (`_load_adapter_with_info` order/errors), `:371-402` (`load_adapter`/`inspect_adapter`), `src/socius_engine/cli/commands/run.py:16,71-74` (CLI loading/refusal). Tests: `tests/unit/test_d53_api_adapters.py::test_builtin_adapters_resolve_and_inspect`, `::test_protocol_handshake_refuses_mismatch_with_typed_error`, `::test_validate_adapter_rejects_non_protocol_object`, `::test_module_class_path_loads_and_reports_clear_errors`, `::test_in_process_registry_register_inspect_unregister`, `::test_entry_point_group_resolution_precedes_builtins`, `::test_cli_refuses_unknown_and_mismatched_adapter_paths`; integration `tests/integration/test_d53_api_parity.py::test_test_defined_adapter_loads_by_path_and_runs_a_tick`.

**Command + output.** Covered by A1 commands (`15 passed`, `5 passed`). The mismatch unit test asserts `.expected == "1.0"`, `.actual == "0.9"` and both values in the message; the CLI test asserts `exit_code != 0` and output contains `expected 1.0` / `got 0.9`; the integration test defines `HostAdapter` in a temporary module outside `src/`, loads it via `module:Class` through both the API and `socius run --adapter` and commits a tick.

---

## A3 — Existing CLI/digest behaviour unchanged

**Claim.** No prompt, schema, dispatcher or `TickReport.deterministic_digest()` contract changed. `socius run` still builds the same engine wiring/session id (`run:{seed}`), trace output path and printing; the only runtime changes are adapter resolution through the shared loader and the DB connection split (reader `socius_ro` / writer `socius_rw`). Existing CLI tests remain green (the 0-tick tests now fake `open_role_connections` instead of the removed local `Neo4jConnection` use), the existing D37 serial-vs-batched integration parity test remains green after provisioning the role users, and the new API-vs-CLI 11-tick digest parity test is byte-identical. The baseline import guard was narrowly corrected to match import statements (not the required `socius_engine.adapters` entry-point string) without changing its intent.

**Where.** `src/socius_engine/cli/commands/run.py:71-111` (adapter load + role connections; same engine wiring), `tests/unit/test_d37_cli.py:39-57,250,266,295` (fake role connections), `tests/integration/test_d37_cli_parity.py:44-58,90` (reseed provisions roles). Tests: `tests/unit/test_d37_cli.py`, `tests/unit/test_batching.py`, `tests/integration/test_d37_cli_parity.py`, `tests/integration/test_d53_api_parity.py`.

**Command + output.** Full suites in A9 (`1172 passed`, `169 passed`, `6 passed`); targeted `test_d53_api_parity.py` is in the 5-passed command in A1.

---

## A4 — R1 packaging (files, extras, wheel+sdist, wheel data paths, clean-venv quickstart, mypy strict widened)

**Claim.** `LICENSE` (MIT, matching `pyproject.toml:7`), `src/socius_engine/py.typed`, project URLs and the documented `dev` optional extra (mirroring the PEP 735 dev group; core dependencies unchanged) are added; `pyproject.toml` force-includes `migrations/` and `world/demo_v1.json` inside the wheel (`socius_engine/migrations`, `socius_engine/world/demo_v1.json`) and restricts the sdist to source/data only (no `.venv`/`.runtime`/traces/benchmarks). Runtime data paths resolve through `importlib.resources` (`graph/resources.py`, used by `graph/migrations.py:21`, `cli/commands/common.py:46`, `orchestrator/tick_engine.py:88`, `orchestrator/intent_rules.py:20`) with a source-checkout fallback. `Makefile:46` and CI `.github/workflows/ci.yml:32` widen `mypy --strict` to the whole `src/socius_engine` package; strict mypy is clean on 87 source files (previously errors in `cli/commands/{bench,consistency,conflict_test}.py` were fixed, not hidden). The integration test builds a wheel+sdist offline, asserts wheel/sdist contents, reduces to a clean venv (locked runtime deps only, no project source), installs the wheel with `--no-deps`, and runs a mock quickstart to committed ticks through both the API and console script; the installed wheel resolves intent rules (16), ambient beats (6), migrations and the demo fixture.

**Where.** `LICENSE:1`, `src/socius_engine/py.typed`, `pyproject.toml:17-23` (license/authors/classifiers unchanged), `:44-51` (`dev` extra), `:57-61` (URLs), `:69-88` (wheel force-include + sdist `only-include`), `src/socius_engine/graph/resources.py:1-63`, `src/socius_engine/graph/migrations.py:21`, `src/socius_engine/cli/commands/common.py:19,46`, `src/socius_engine/orchestrator/tick_engine.py:88`, `src/socius_engine/orchestrator/intent_rules.py:20`, `Makefile:46,58`, `.github/workflows/ci.yml:32`, `docs/engineering/API.md`. Tests: `tests/unit/test_d53_packaging.py::test_p1_packaging_files_metadata_and_extras`, `::test_p1_resource_paths_resolve_consistently`, `::test_makefile_typecheck_widened_and_viewer_points_at_trace_viewer`; integration `tests/integration/test_d53_packaging.py::test_wheel_and_sdist_contents_and_clean_venv_quickstart`.

**Command + output.** Targeted in A1 (`15 passed` unit/packaging, `5 passed` integration including the wheel test). Wheel check in the integration test asserts `socius_engine/py.typed`, all migrations, `socius_engine/world/demo_v1.json`, Cypher templates (`.../graph/cypher/write/T2_speak.cypher`), `api/engine.py`, MIT license metadata, `Provides-Extra: dev`, Repository URL; sdist contains `src`/`migrations`/`world`/`LICENSE` and no `.venv`/`.runtime`/traces/benchmarks and is <5 MB. `mypy --strict src/socius_engine` -> `Success: no issues found in 87 source files` (A9).

---

## A5 — R2 compose profile (worker-only, healthchecks, shutdown, `Makefile:55`, `.env.example`)

**Claim.** `docker-compose.yml` adds a worker-only `worker` service under `profiles: ["app"]` (no server, UI or viewer service): it depends on `neo4j` being healthy, runs `socius init-world` then `python -m socius_engine.api.worker` with the role credentials and isolated `UV_PROJECT_ENVIRONMENT`, has a ready-file `healthcheck`, `stop_grace_period: 15s` and `restart: unless-stopped`. `api/worker.py` writes the readiness file atomically after the first committed tick, handles SIGTERM/SIGINT cross-platform to finish the current tick and close the engine cleanly, and removes the readiness file on exit. `Makefile:55` now points `viewer` at the committed `tools/watch_trace.py` (no nonexistent `ui/`), and a `build` target was added. `.env.example` lists every `Settings` field including the four DB role variables (completeness test + `audit_repo` env check both 0 warn). `docker compose --profile app config` renders the worker profile successfully.

**Where.** `docker-compose.yml:84-120` (`worker` service, profile `app`, `UV_PROJECT_ENVIRONMENT`, ready-file healthcheck, `stop_grace_period`), `:126` (`uv-cache` volume), `src/socius_engine/api/worker.py:28-183` (atomic ready file, signal handlers, loop, cleanup), `Makefile:55` (`viewer`), `:58` (`build`), `.env.example:1-14` (role variables). Tests: `tests/unit/test_d53_packaging.py::test_p4_compose_app_profile_is_worker_only_with_healthcheck_and_shutdown`, `::test_p4_worker_only_app_profile_has_no_external_server_dependency`, `::test_env_example_completeness_matches_settings`, `tests/unit/test_d53_api_adapters.py::test_worker_writes_ready_file_and_stops_after_max_ticks`.

**Command + output.**
```
$ docker compose --profile app config >/dev/null
(exit 0; rendered worker has profiles: app, healthcheck, stop_grace_period: 15s, UV_PROJECT_ENVIRONMENT)
```
Unit tests in A1 (`15 passed`); `make audit` reports no `cli`/`make`/`compose`/`env` warnings.

---

## A6 — R3 DB split (`socius_ro`/`socius_rw` provisioning + wiring, four docstrings, `run_admin_query` decision, ro-cannot-write test)

**Claim.** `graph/provisioning.py:provision_role_users` creates/updates the distinct `socius_ro` and `socius_rw` credentials (idempotent; same-password re-run handled), attempts `GRANT ROLE reader/editor` (Enterprise) and gracefully ignores the unsupported administration command on Neo4j 5.26 Community where RBAC is absent. Product wiring opens `open_role_connections`: reader connection uses `READ_ACCESS` session mode for `GraphRepository` (which also pins its own private `_session()` to `READ_ACCESS`), writer connection uses the `socius_rw` credentials for `Writer`; the admin `neo4j_user` remains the documented path for migrations/seeding/provisioning and `run_admin_query`. The four docstrings were made truthful (`graph/__init__.py:1-6`, `graph/connection.py:1-9`, `graph/repository.py:1-10`, `domain/invariants.py` INV-07), and `run_admin_query` (`graph/maintenance.py:38`) is kept as the single documented admin/maintenance generic-Cypher escape hatch. The integration test provisions twice, connects both roles, proves a reader-session write raises `Neo4jError` with `code == "Neo.ClientError.Statement.AccessMode"`, proves `GraphRepository._session()` on a write driver is also read-only, proves the writer session can write/delete, and proves the admin `run_admin_query` path works. **Honest limitation:** on Neo4j 5.26 Community RBAC `GRANT ROLE` is unsupported, so `socius_ro` cannot write because its product connection/session is `READ_ACCESS`; on Enterprise the reader role grant adds DB-level enforcement.

**Where.** `src/socius_engine/graph/provisioning.py:1-100`, `src/socius_engine/graph/connection.py:88-140` (`RoleConnections`/`open_role_connections`/`READ_ACCESS`), `src/socius_engine/graph/repository.py:1-10,30-32` (`_session` `READ_ACCESS`), `src/socius_engine/graph/__init__.py:1-6`, `src/socius_engine/graph/maintenance.py:38-62`, `src/socius_engine/domain/invariants.py:64-70`, `src/socius_engine/config/settings.py:21-33` (role fields), `src/socius_engine/cli/commands/common.py:115-125` (provision on init), `src/socius_engine/api/engine.py:341+` and `src/socius_engine/cli/commands/run.py:87-95` (role wiring), `src/socius_engine/cli/commands/consistency.py:40-46` (reader role), `src/socius_engine/cli/commands/bench.py:280-287` (role split in bench). Test: `tests/integration/test_d53_db_roles.py::test_ro_user_cannot_write_and_rw_user_can_against_real_neo4j`.

**Command + output.** Covered by the `5 passed in 4.57s` integration command in A1.

---

## A7 — Manifest pair + eligibility (`mock_restamp`) + mock re-stamp at the implementation commit

**Claim.** The V1 prompt-affecting manifest is byte-identical before and after D53 (`hashes_equal: true`, `changed_hashes: []`, `changed_fields: []`, `digest_changed: false`, `dispatch_changed: false`), because no prompt/schema/world/dispatch/digest semantics changed. Recorded under `benchmarks/results/external/ab-d53-manifests/{base,new,eligibility}.json`; base and new SHA-256 `4cac7b21e525c33e6b9266d4ef64735b85c34997850fc6b495910cae4da72222` are identical, eligibility SHA-256 `19f1ada3279187eed8e161d7a27178c3f7ff2d7750cf46eea424791424faf8d7` records `verdict: "mock_restamp"`, `pair_required: false`, `reasons: []` with `activation_count: 1` (the gate's deterministic API/adapter activation; no provider activation is claimed or needed — the manifest itself is unchanged). Mock summaries were regenerated at clean implementation commit `0b1a2f6ee322cf6b2b066df223ae145f3cfa4c15` (`dirty=False` for every row): 30/30 main rows and 40/40 ablation rows; compared with the previous `67175fa` summaries, only `commit` (all rows) and `wall_s` (30/40 rows) changed — active turns, context tokens, degraded counts, `consistency_ok`, and all other columns are identical, confirming no behavioural/digest change.

**Artefacts / commands.**
```
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python tools/prompt_manifest.py manifest --s2 --out benchmarks/results/external/ab-d53-manifests/new.json
$ .venv/bin/python tools/prompt_manifest.py eligibility --base benchmarks/results/external/ab-d53-manifests/base.json --new benchmarks/results/external/ab-d53-manifests/new.json --activation-count 1 --out benchmarks/results/external/ab-d53-manifests/eligibility.json
# -> "verdict": "mock_restamp", "pair_required": false, "reasons": [], hashes_equal: true
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv .venv/bin/socius bench --scenarios demo --configs graphrag,vector,full --seeds 1,2,3,4,5 --horizons 50,200 --out benchmarks/results
bench complete 30 runs → benchmarks/results/summary.csv
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY UV_CACHE_DIR=$PWD/.venv/.cache/uv .venv/bin/socius bench --scenarios demo --configs graphrag --seeds 1,2,3,4,5 --horizons 50,200 --ablations activation,batching,grammar --out benchmarks/results/ablations
bench complete 40 runs → benchmarks/results/ablations/summary.csv
```
Row audit: `benchmarks/results/summary.csv` rows 30, commits `{0b1a2f6...}`, dirty `{False}`, changed columns vs `HEAD` `{'commit': 30, 'wall_s': 30}`; `ablations/summary.csv` rows 40, commits `{0b1a2f6...}`, dirty `{False}`, changed columns `{'commit': 40, 'wall_s': 39}`.

---

## A8 — Honest reading (what this gate does and does not prove; negative/limitation results)

**Claim.** D53 proves host embedding and adapter loading deterministically: the public API drives real committed ticks against Neo4j, the reference loop reproduces `socius run --mock` digests exactly, a custom adapter class outside `src/` loads by `module:Class` through both API and CLI, unknown/broken/mismatched adapters are refused with typed errors and non-zero CLI exits, and an installed wheel runs a mock quickstart to committed ticks using its bundled migrations/fixture/Cypher data. It does **not** claim any model-behaviour change: no prompt/schema/digest/dispatch semantics changed and the V1 manifest pair is identical; no provider pair was run and the mock summaries were re-stamped solely at the implementation commit (A7). It also does not claim database-level RBAC enforcement on Neo4j 5.26 Community: `GRANT ROLE` is unsupported there (`UnsupportedAdministrationCommand`), so the `socius_ro` read-only guarantee is enforced by the reader connection/session `READ_ACCESS` mode and distinct credentials (the integration test proves the actual `AccessMode` refusal and that `GraphRepository._session()` is read-only even on a write driver); Enterprise additionally receives reader/editor role grants. P3 conformance-kit packaging is not in this gate (stays after D54). `run_admin_query` deliberately remains the one admin generic-Cypher maintenance path (documented, not on the product turn path), and the admin password/role settings remain required for migrations/seeding/provisioning.

**Where.** A4/A6/A7 evidence above; `src/socius_engine/graph/provisioning.py:1-12,70-100`, `src/socius_engine/graph/connection.py:113-140`, `docs/engineering/API.md` (compose/role/limitation notes).

---

## A9 — No regression (lint/format/mypy, unit/contract/e2e, integration/concurrency, `make audit` 0 fail)

**Claim.** On the final tree (implementation commit `0b1a2f6`, `main` merged -> `Already up to date.`): `ruff check .` clean; `ruff format --check .` `241 files already formatted`; `mypy --strict src/socius_engine` `Success: no issues found in 87 source files`; unit/contract/e2e `1172 passed`; integration `169 passed`; concurrency `6 passed`; `make audit` `0 fail, 1 warn` (the documented TD-010 DOCX checkout-mtime WARN; `main` gives `0 fail, 0 warn, 8 info`), with the D53-specific operator-visible INFO rows (worker stub etc.). The mock summaries are stamped `0b1a2f6` (`dirty=False`).

**Commands + output.**
```
$ .venv/bin/ruff check .
All checks passed!
$ .venv/bin/ruff format --check .
241 files already formatted
$ MYPY_CACHE_DIR=/tmp/d53-mypy-final .venv/bin/mypy --strict src/socius_engine
Success: no issues found in 87 source files
$ env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -q -o addopts="" -p no:cacheprovider
1172 passed in 4.16s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/integration -q -o addopts="" -p no:cacheprovider
169 passed in 18.85s
$ PYTHONPATH=/private/tmp/d70-shim env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/concurrency -q -o addopts="" -p no:cacheprovider
6 passed in 5.58s
$ UV_CACHE_DIR=$PWD/.venv/.cache/uv make audit
audit: 0 fail, 1 warn, 7 info   # before committing the re-stamped results; after the final commit the two bench stamps report INFO and it is 0 fail, 1 warn, 9 info
WARN thesis             DOCX is older than its sources; rebuild it docs/thesis/praca inzynierska Marcin Nisio.docx
```

---

## A10 — Scope boundary

**Claim.** Changed paths are exactly the declared `ImplementerWrite` areas plus disclosed companion edits: `src/socius_engine/api/**` (new public API/engine/mock/worker/loader), `src/socius_engine/cli/**` (run/common/consistency/conflict_test/bench), `src/socius_engine/graph/**` (resources/provisioning/connection/repository/migrations/maintenance/__init__), `src/socius_engine/orchestrator/{tick_engine,intent_rules}.py`, `src/socius_engine/simulation/adapter.py`, `src/socius_engine/config/settings.py` (companion role fields), `src/socius_engine/domain/invariants.py` (mandated INV-07 docstring), `src/socius_engine/simulation/__init__.py` (companion re-exports), `src/socius_engine/py.typed` (new), `pyproject.toml`, `LICENSE`, `uv.lock` (companion metadata for the new `dev` extra), `Makefile`, `docker-compose.yml`, `.env.example`, `.github/workflows/ci.yml` (companion mypy scope line), `tests/**` (new D53 tests + updated D37 CLI/parity fakes and baseline import guard), `benchmarks/results/external/ab-d53-manifests/*`, re-stamped `benchmarks/results/{summary.csv,summary.json,ablations/summary.csv,ablations/summary.json}`, `docs/engineering/API.md` (new) and `docs/engineering/AUDIT_ANSWERS.md`. No `TASKS.md`, `BACKLOG.md`, `AUDIT_REPORT.md`, `TECH_DEBT.md`, `README.md`, `docs/thesis/**` or DOCX edit; no new prompt/schema/world-behaviour change; no D54+ feature (no ingress record, no failure semantics, no tick budget, no interactive profile/latency probe, no scale mode, no clock change, no multi-client/participant/geometry).

**Where.** `git diff --name-status main...HEAD` (checked before the evidence commit) and the accompanying files listed above.

---

## Open questions / residual limitations

- Neo4j 5.26 Community has no RBAC (`GRANT ROLE` unsupported); the DB split is enforced by distinct `socius_ro`/`socius_rw` credentials plus `READ_ACCESS` for the reader on Community, with role grants applied on Enterprise. This is stated in `graph/provisioning.py`/`docs/engineering/API.md` and in A6/A8.
- The `.env.example` and `docs/guides/RUN_GUIDE.md` still describe single-user examples in places outside this gate's write scope (`README.md` is architect-owned and carries the old known-deviation note; architect housekeeping can update the narrative).
- `uv.lock` was updated for the new `dev` optional extra; `uv run` in an offline sandbox uses the local `.venv/.cache/uv`, as recorded in A9.
