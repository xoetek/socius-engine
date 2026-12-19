# AUDIT_REPORT

Gate: D27
Commit: bfa48f82424f2197570c5e441f2278420cb2ed77
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 52 — independent feature audit of `feature/d27-bench-runtime` for gate **D27** (runtime:
> shared async Neo4j driver factory and scoped notification-logger silencing). Evidence was read
> from the active worktree resolved by `automation/workflow/gate-root.sh --status`, never from
> `main`'s older evidence. This is not a cleanup gate; `CLEANUP_ANSWERS.md` and `TECH_DEBT.md` were
> not used as evidence. Read-only audit: no `src/**`, `tests/**`, `benchmarks/**`, `world/**`,
> `automation/**`, `tools/**`, `Makefile`, DOCX, `TASKS.md`, `BACKLOG.md` or `TECH_DEBT.md` was
> edited. Only `docs/engineering/AUDIT_REPORT.md` was written; nothing was merged or pushed and no
> worktree was created or removed.

**Phase (actual).** Feature audit, first round of D27. `TASKS.md` carries `Gate: D27`,
`Worktree: .worktrees/d27-bench-runtime`, `Branch: feature/d27-bench-runtime`,
`Lifecycle: implementing` (advisory per `WORKFLOW.md`). The implementer’s state is
`AUDIT_ANSWERS.md` → `Status: READY_FOR_AUDIT`, `Round: D27-R1`.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d27-bench-runtime` (resolved by `automation/workflow/gate-root.sh --status`) |
| Branch | `feature/d27-bench-runtime` (matches `TASKS.md`) |
| Audited commit (branch HEAD) | `bfa48f82424f2197570c5e441f2278420cb2ed77` |
| `main` | `d1de5d36a95c26ffdf9588b5c3b147235f8396e5` — **contained** (`Contains main: yes`) |
| Branch commits ahead of `main` | `b15a2d4` (code), `c2c356c` (re-stamp + evidence), `7dacbe0` (merge main), `bfa48f8` (evidence refresh) |
| Worktree state | `Clean: yes` before and after the audit |
| Contract edit | `git diff main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md` **empty** |
| Out-of-scope paths | `git diff main...HEAD -- docs/thesis world benchmarks/evidence Makefile tools .github` **empty** |

```text
$ automation/workflow/gate-root.sh --status
Gate: D27
Lifecycle: implementing
Branch: feature/d27-bench-runtime
Worktree: /mnt/e/Goodies/Repos/socius-engine/.worktrees/d27-bench-runtime
HEAD: bfa48f8
Contains main: yes
Clean: yes
Contract: /mnt/e/Goodies/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /mnt/e/Goodies/Repos/socius-engine/.worktrees/d27-bench-runtime (write AUDIT_ANSWERS/AUDIT_REPORT/CLEANUP_ANSWERS/TECH_DEBT here)

$ git diff --stat main...HEAD
 benchmarks/harness/ab_external.py              |  28 ++--
 benchmarks/harness/evidence.py                 |  30 ++--
 benchmarks/harness/external_pilot.py           |  32 ++--
 benchmarks/harness/scale.py                    |  30 ++--
 benchmarks/results/ablations/summary.csv       |  80 +++----
 benchmarks/results/ablations/summary.json      | 240 ++++++++------------
 benchmarks/results/summary.csv                 |  60 +++----
 benchmarks/results/summary.json                | 180 +++++++----------
 docs/engineering/AUDIT_ANSWERS.md              | 210 ++++++++++++++
 src/socius_engine/cli/commands/bench.py        |  13 +-
 src/socius_engine/graph/__init__.py            |   3 +-
 src/socius_engine/graph/connection.py          |  33 +++-
 tests/conftest.py                              |  11 +-
 tests/integration/test_d25_prompt_capture.py   |   6 +-
 tests/unit/test_d27_driver_factory.py          | 145 +++++++++++++
```

---

## 2. Commands run (in the active worktree at `bfa48f8`)

GNU `make` is not installed in this WSL distro (`command -v make` → not found), so the exact
Makefile target commands were run through `uv run --no-sync`. `UV_CACHE_DIR`/cache directories were
redirected to `/tmp`; no repository file was modified.

| Command | Output |
|---|---|
| `UV_CACHE_DIR=/tmp/audit-d27-uv uv run --no-sync python tools/audit_repo.py` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`) |
| same audit on `main` (`/mnt/e/Goodies/Repos/socius-engine`) | `audit: 0 fail, 1 warn, 8 info` — same DOCX mtime WARN |
| `uv run --no-sync pytest tests/unit/test_d27_driver_factory.py -o addopts="" -q` | `6 passed` |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run --no-sync pytest tests/unit tests/contract tests/e2e -o addopts="" -q` | `350 passed, 1 skipped in 8.21s` (skip is the pre-existing D25 raw-traces-absent test) |
| `PYTHONPATH=/tmp/d27_support D27_NEO4J_TUNNEL_PORT=7688 uv run --no-sync pytest tests/integration -o addopts="" -q` | `46 passed in 9.96s` (`real 13.46s`) |
| same env `pytest tests/concurrency -o addopts="" -q` | `6 passed in 16.08s` (`real 19.57s`) |
| `uv run --no-sync ruff check .` | `All checks passed!` |
| `uv run --no-sync ruff format --check .` | `166 files already formatted` |
| `uv run --no-sync mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 47 source files` |

The single audit `WARN` is `DOCX is older than its sources` — the documented mtime checkout artefact
(`tools/audit_repo.py:134-145`, TD-010b). No thesis source, DOCX or `docs/thesis/**` file changed in
the branch; both the worktree and `main` report `0 fail` in the same environment. The two
`docs/thesis` link `FAIL`s named in the role prompt do not reproduce. The Neo4j integration runs
used the approved env-only connectivity shim (`/tmp/d27_support/sitecustomize.py`): it routes Bolt
to an existing Neo4j loopback port and provides the testcontainer connection URL; it patches no
repository code, no Neo4j driver behaviour and no logging. The integration/concurrency/A4 suites
were run sequentially against that single Neo4j instance (an earlier audit attempt that ran them in
parallel failed on shared-graph lock contention, not on code; rerun sequentially all green).

---

## 3. Acceptance — D27 (independently verified)

| # | Requirement | Verdict | Evidence (verified in this tree, not copied from the answers) |
|---|---|---|---|
| A1 | Shared factory sets `notifications_min_severity="OFF"` | **pass** | `src/socius_engine/graph/connection.py:27-36` (`create_async_driver` forces `"OFF"`, preserves `auth` and arbitrary config kwargs, and resolves caller-supplied severity to `"OFF"`); `Neo4jConnection` delegates at `:43`; exported at `src/socius_engine/graph/__init__.py:11,60`. Tests `tests/unit/test_d27_driver_factory.py::test_create_async_driver_forces_off_preserves_auth_and_config`, `::test_neo4j_connection_uses_factory_with_off`, `::test_factory_overrides_caller_notification_severity` (exact kwargs assertions fail if the flag is removed). |
| A2 | Every driver site uses the factory | **pass** | All seven sites use `create_async_driver`: `cli/commands/bench.py:157`, `benchmarks/harness/scale.py:159`, `benchmarks/harness/ab_external.py:202`, `benchmarks/harness/evidence.py:142`, `benchmarks/harness/external_pilot.py:89`, `tests/conftest.py:42`, `tests/integration/test_d25_prompt_capture.py:127`. Independent `rg "AsyncGraphDatabase\.driver\(" src tests benchmarks tools automation --glob '*.py'` returns only `connection.py:36`. Repo-shape AST test `test_raw_driver_calls_only_in_factory_module` passes. URL/auth arguments are unchanged at every site. |
| A3 | Notification logger silenced safely | **pass** | `src/socius_engine/graph/connection.py:16-24,34` sets only logger `neo4j.notifications` to `logging.ERROR` on import and factory call; no global `logging.disable` remains anywhere (`rg "logging\.disable" src tests benchmarks tools automation --glob '*.py'` → no output, and the four harness modules removed their previous `logging.disable(logging.WARNING)`). `test_notification_logger_is_error_after_import_and_factory_call` asserts the notification logger is ERROR, an unrelated WARNING logger is unchanged, and `logging.root.manager.disable == 0`. |
| A4 | One-row speed measured ≤ 10 s | **pass** | Independent timed run at `bfa48f8` with the exact command `socius bench --scenarios demo --configs graphrag --seeds 1 --horizons 50 --out /tmp/audit-d27-a4-final`: `real 5.20`, row `wall_s=2.005`, `active_turns=55`, `agent_ticks=150`, `activation_ratio=0.3667`, `calls_per_tick=1.1`, `context_tokens_mean=730.8`, `context_tokens_max=886`, `degraded=0`. Repeated warm runs were 7.50 s and 8.04 s; occasional cold-start runs on the `/mnt/e` mount reached 10–15 s from `uv`/filesystem startup while the inner row `wall_s` stayed ~2.0 s. Implementer’s recorded 5.66 s is consistent. Baseline was 49.6 s. |
| A5 | Full re-stamp fast and numbers unchanged | **pass** | Re-ran both full commands independently to fresh `/tmp/audit-d27-full`: matrix `real 199.74` (30 rows), ablations `real 328.11` (40 rows), total **527.85 s = 8.80 min ≤ 15 min**. Independent comparison found **0 deterministic-column diffs** on all 30 + 40 rows against both the committed files and `main`’s pre-D27 files (columns `config, ablation, scenario, seed, ticks, active_turns, agent_ticks, activation_ratio, calls_per_tick, context_tokens_mean, context_tokens_max, degraded, batched, activation_selective, structured_mode, notes, consistency_ok, provider, model`). Only `commit`, `wall_s`, `hardware` changed. Committed `summary.{csv,json}` and `ablations/summary.{csv,json}` carry one commit `b15a2d476ced05d99b2fe1a448e2851919b3c224`, `dirty=False`, `git merge-base --is-ancestor` rc 0; no `src/tests/bench/benchmarks/harness` changes between that stamp and HEAD (audit reports `only docs/artefacts changed since`). Committed sum `wall_s` = 179.077 + 339.894 = 518.971 s. |
| A6 | Integration suite green | **pass** | `tests/integration` → `46 passed in 9.96s` (wall `real 13.46s` recorded), env-only connectivity shim, no threshold required. |
| A7 | Mechanical gate | **pass** | `make audit` equivalent `0 fail, 1 warn (DOCX mtime), 8 info`; ruff check + format clean (166 files); mypy strict clean (47 files); unit/contract/e2e `350 passed, 1 skipped`; integration `46 passed`; concurrency `6 passed`. |
| A8 | Honest scope | **pass** | Diff contains only the shared driver factory/export, seven call-site replacements, removal of the four pre-existing global `logging.disable` lines, the D27 unit test, the re-stamped summary files and `AUDIT_ANSWERS.md`. No `domain/`, `orchestrator/`, `inference/`, `simulation/`, `world/`, prompts, metrics, seeds, horizons, configs or provider code changed. D27-T4 was not implemented (no session/query changes). No quality/behaviour claim is made; the change is wall-time tooling only. |

---

## 4. Scope check

* **No behaviour/metric/world/prompt/inference change:** the only executable `src` change is the
  driver factory plus replacing raw driver construction; `orchestrator/`, `domain/`, `inference/`,
  `simulation/`, `world/**`, `benchmarks/evidence/**`, `docs/thesis/**`, DOCX, `tools/**`, CI and
  Makefile are untouched.
* **No contract edit:** `TASKS.md` and `BACKLOG.md` are identical to `main`.
* **Write allowance respected:** only the four allowed `benchmarks/results/**` summary files were
  rewritten; gitignored traces were not committed; no other benchmark artefact changed.
* **Parked/conditional work not implemented early:** T4 was correctly skipped because T1+T2 met A4
  and A5; D28 and D23’s retained branch were untouched.
* **Non-blocking observation:** the repo-shape AST test (`tests/unit/test_d27_driver_factory.py`)
  matches the literal `AsyncGraphDatabase.driver` name; an aliased future import could evade it,
  though the current repo has no such call (independently confirmed by `rg`). No action required
  for this gate.

---

## 5. Blockers

None.

---

## 6. Required remediation for this gate

None.

---

## 7. Verdict

**PASS.** D27 does exactly what the contract asks: one shared async driver factory forces
`notifications_min_severity="OFF"`, only the `neo4j.notifications` logger is kept quiet (no global
disable), every raw driver site in the repo uses the factory, one-row runtime is ~5 s (internal
wall ~2 s vs 49.6 s baseline), and both the 30-row matrix and 40-row ablations re-stamp in 8.80 min
with every required deterministic column identical to the pre-D27 tracked rows. Independent
mechanical gates (audit, ruff, mypy strict, unit/contract/e2e, integration, concurrency) are green.
Ready for merge: **yes**; no waiver is needed or recorded.
