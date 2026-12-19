# AUDIT_REPORT

Gate: D28
Commit: 3cb27fd86575c05692d86345ab0add93c6228c81
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 54 — independent feature audit of `feature/d28-ci-notify` for gate **D28** (CI green and
> notification hygiene). Evidence was read from the active worktree resolved by
> `automation/workflow/gate-root.sh --status`, never from `main`'s older evidence. This is not a
> cleanup gate; `CLEANUP_ANSWERS.md` and `TECH_DEBT.md` were not used as evidence. Read-only audit:
> no `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`, `Makefile`,
> DOCX, `docs/thesis/**`, `TASKS.md`, `BACKLOG.md` or `TECH_DEBT.md` was edited. Only this file was
> written; nothing was merged or pushed and no worktree was created or removed.

**Phase (actual).** Feature audit, first round of D28. `TASKS.md` carries `Gate: D28`,
`Worktree: .worktrees/d28-ci-notify`, `Branch: feature/d28-ci-notify`,
`Lifecycle: implementing` (advisory per `WORKFLOW.md`). The implementer's state is
`AUDIT_ANSWERS.md` → `Status: READY_FOR_AUDIT`, `Round: D28-R1`.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d28-ci-notify` (resolved by `automation/workflow/gate-root.sh --status`) |
| Branch | `feature/d28-ci-notify` (matches `TASKS.md`) |
| Audited commit (branch HEAD) | `3cb27fd86575c05692d86345ab0add93c6228c81` |
| `main` | `595ec669ce44ddd3effa34dab1c2e50d792b3da4` — **contained** (`Contains main: yes`) |
| Worktree state | `Clean: yes` before and after the audit |
| Contract edit | `git diff main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md` **empty** |
| Out-of-scope paths | `git diff main...HEAD -- src tests benchmarks world docs/thesis pyproject.toml` **empty** |

```text
$ automation/workflow/gate-root.sh --status
Gate: D28
Lifecycle: implementing
Branch: feature/d28-ci-notify
Worktree: /mnt/e/Goodies/Repos/socius-engine/.worktrees/d28-ci-notify
HEAD: 3cb27fd
Contains main: yes
Clean: yes
Contract: /mnt/e/Goodies/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /mnt/e/Goodies/Repos/socius-engine/.worktrees/d28-ci-notify (...)

$ git diff --stat main...HEAD
 .github/workflows/ci.yml                |  17 +-
 .pi/extensions/gate-watch.ts            |  30 ++--
 .pi/extensions/role-notify.ts           |   7 +-
 .python-version                         |   1 +
 automation/tests/test-sandbox.ts        | 148 +++++++++++++++++
 automation/tests/test-workflow.sh       | 100 ++++++++++--
 automation/workflow/_common.sh          |   0
 automation/workflow/check-role-scope.sh |   0
 automation/workflow/gate-loop.sh        |  14 +-
 automation/workflow/role.sh             |   2 +-
 automation/workflow/run-role.sh         |   0
 docs/engineering/AUDIT_ANSWERS.md       | 279 ++++++++++++++++++++++++++++++++
 docs/engineering/WORKFLOW.md            |   5 +-
 13 files changed, 572 insertions(+), 31 deletions(-)
```

---

## 2. Commands run (in the active worktree at `3cb27fd`)

GNU `make` and `shellcheck` are not installed in this WSL distro (`command -v make` and
`command -v shellcheck` → not found), so the exact Makefile target commands were run through
`uv run --no-sync`; shell syntax was checked with `bash -n`. Caches were redirected to `/tmp`; no
repository file was modified.

| Command | Output |
|---|---|
| `UV_CACHE_DIR=/tmp/socius-uv-cache-d28 uv run --no-sync python tools/audit_repo.py` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`) |
| same audit on `main` (`/mnt/e/Goodies/Repos/socius-engine`) | `audit: 0 fail, 1 warn, 8 info` — same DOCX mtime WARN |
| `uv run --no-sync ruff check .` | `All checks passed!` |
| `uv run --no-sync ruff format --check .` | `166 files already formatted` |
| `uv run --no-sync mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 47 source files` |
| `.venv/bin/python -V` | `Python 3.11.18` |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY uv run --no-sync pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `350 passed, 1 skipped in 6.24s` |
| `PYTHONPATH="$PWD/src:/tmp/d27_support" D27_NEO4J_TUNNEL_PORT=7688 uv run --no-sync pytest tests/integration -o addopts="" -q -p no:cacheprovider` | `46 passed in 10.53s` |
| same env `pytest tests/concurrency -o addopts="" -q -p no:cacheprovider` | `6 passed in 14.66s` |
| `node automation/tests/test-prompt-consistency.mjs` | `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` |
| `bash automation/tests/test-workflow.sh` | `All workflow script tests passed.` (all 23 cases, incl. direct `run-role.sh` execution and 4 notification cases) |
| `npx --no-install tsc -p automation/tests/tsconfig.types.json` | `TSC OK` |
| `npx --no-install tsx automation/tests/test-sandbox.ts` | `All 19 sandbox/extension tests passed.` |
| `bash -n automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` | `bash -n OK` |
| `git ls-files -s automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` | all 12 entries `100755` |

The single audit `WARN` is `DOCX is older than its sources` — the documented mtime checkout
artefact (`tools/audit_repo.py`); identical on `main`. No thesis source or DOCX changed in the
branch, and the two `docs/thesis` link `FAIL`s named in the role prompt do not reproduce. The
integration/concurrency runs used the approved env-only connectivity shim
(`/tmp/d27_support/sitecustomize.py`) against the existing `d27-neo4j` container; it patches no
repository code, driver behaviour or logging. The two suites were run sequentially.

Environment-limited checks (recorded, not code failures): the npm registry returns `403` in this
sandbox, so the CI `npm install --no-save --no-package-lock --no-audit --no-fund typescript@7.1.2
@types/node@26.6.12 typebox@1.3.27` step and the `npx --yes esbuild` syntax parse could not be
repeated locally; `node_modules` already contained the exact pinned `typescript@7.1.2`,
`@types/node@26.6.12`, `typebox@1.3.27`, and `tsc` + all sandbox tests passed against them.
`shellcheck` is likewise unavailable locally; `bash -n` passed and the CI `shellcheck` job is
unchanged. Per the D28 contract these registry/shellcheck steps are left to the CI run (A8).

---

## 3. Acceptance — D28 (independently verified)

| # | Requirement | Verdict | Evidence (verified in this tree, not copied from the answers) |
|---|---|---|---|
| A1 | CI Python pinned to 3.11 | **pass** | `.python-version:1` = `3.11`; `.github/workflows/ci.yml:8-9` sets workflow env `UV_PYTHON: "3.11"`, and every Python job (`lint` `:16-18`, `typecheck` `:26-28`, `unit` `:36-38`, `integration` `:47-49`, `concurrency` `:57-59`) uses `astral-sh/setup-uv@v3` with `python-version: "3.11"` before `uv sync --frozen`. `git diff main...HEAD -- pyproject.toml` is empty, so `filterwarnings = ["error", ...]` (`pyproject.toml:75-81`) is unchanged. Local suites passed under CPython 3.11.18 (unit/contract/e2e 350 passed + 1 skipped; integration 46; concurrency 6). |
| A2 | Executable script modes | **pass** | `git ls-files -s` shows `100755` for all 12 `automation/{workflow,runtime,tests}/*.sh`; `_common.sh`, `check-role-scope.sh`, `run-role.sh` have zero content diff (mode only), `role.sh` only forwards `PI_CONDUCTOR` (`automation/workflow/role.sh:49`). `bash automation/tests/test-workflow.sh` passes including the direct-execution `run-role.sh` cases (`test-workflow.sh:275-302`). |
| A3 | workflow-scripts dependency order | **pass** | `.github/workflows/ci.yml:89-94` installs `typescript@7.1.2 @types/node@26.6.12 typebox@1.3.27` before `test-sandbox.ts`, the esbuild parse (`:95-108`) and strict `tsc` (`:109-112`); the later duplicate install was removed, not any test step, and no `package.json`/`package-lock.json` was added (`node_modules/` is ignored). Local `test-prompt-consistency.mjs`, `test-workflow.sh`, `tsc -p automation/tests/tsconfig.types.json` and `test-sandbox.ts` (19/19) pass. Registry-dependent `npm install`/`esbuild` are recorded above for CI. |
| A4 | Notification regressions covered by tests | **pass** | Role notify (`role-notify.ts:16-26,62-81`): architect entries removed and explicit `role === "architect"` guard, `PI_CONDUCTOR === "1"` guard; conductor sets `PI_CONDUCTOR=1` on child roles (`gate-loop.sh:437`) and WSL launcher forwards it (`role.sh:49`). Gate-loop `audit_verdict` event is still emitted (`gate-loop.sh:472-473`), but PASS/READY transitions notify only at the single merge-ready/blocked exit (`:370-394`), FAIL/PARTIAL notifies only when remediation will run (`:476-482`), cleanup READY notifies once (`:491-493`). Gate-watch baselines `lastEventCount` on target/file change (`gate-watch.ts:237-250`) and only resets on truncation (`:272-275`), with no gate-change replay. Tests: `automation/tests/test-sandbox.ts:968` (rename/target change + new event once + truncation), `:1049` (architect silent, conductor suppressed, standalone implementer/auditor/cleaner notify), `:1108` (subagent suppression unchanged); `automation/tests/test-workflow.sh:413,425,436,446` (PASS→merge-ready once + both events emitted, PASS ready=no→blocked once, FAIL→merge-ready once per transition, cleanup READY + merge-ready once each). Each assertion fails on the old behaviour (e.g. old role-notify would emit architect fallback; old gate-watch reset to 0 on rename and replay G2 history; old gate-loop emitted audit PASS + merge-ready = 2 notifications). |
| A5 | Mechanical gate | **pass** | `audit_repo.py` `0 fail, 1 warn` (DOCX mtime, same on `main`), ruff check + format clean (166 files), mypy strict clean (47 files), unit/contract/e2e 350 passed + 1 skipped, integration 46 passed, concurrency 6 passed under Python 3.11; `tsc` `TSC OK`; `bash -n` OK; `test-workflow.sh` and `test-sandbox.ts` green. `shellcheck` binary absent locally (CI job unchanged and installs it); recorded environment limitation, not a code finding. |
| A6 | Scope | **pass** | Changed paths are exactly `.github/workflows/ci.yml`, `.python-version`, `.pi/extensions/{role-notify,gate-watch}.ts`, `automation/**` scripts/tests, `docs/engineering/WORKFLOW.md` (notification note) and `AUDIT_ANSWERS.md`. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX, `Makefile`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md` or `AUDIT_REPORT.md` change. Benchmark stamps remain valid without re-stamp (`INFO ... only docs/artefacts changed since` for both summaries, stamped `b15a2d4`). |
| A7 | Honest scope | **pass** | CI/notification-tooling only; no product, benchmark, provider-arm, world or quality claim. No CI job or test step removed; `filterwarnings` and all existing checks unchanged; new regression tests added rather than weakened. Parked/out-of-scope work (D23 branch, D29, TD-017/018/019, D26) untouched. |
| A8 | Post-merge CI verification | **post-merge handoff** | Contract-defined post-merge check on `main` (all 10 GitHub Actions jobs green after the merge push, architect records run id/URL in the merge record). Not verifiable from the clean pre-merge worktree and not a pre-merge blocker; the two environment-limited CI steps (npm registry install, shellcheck) run on provisioned GitHub runners. |

---

## 4. Scope check

* **No product behaviour change:** `src/**`, `tests/**`, `benchmarks/**`, `world/**`, prompts,
  inference, configs and metrics are untouched.
* **No contract edit:** `TASKS.md` and `BACKLOG.md` are identical to `main`.
* **No CI weakening:** no job, test step or warning filter removed; dependency install moved earlier
  and `.python-version`/`UV_PYTHON` pin the supported interpreter.
* **No re-stamp:** benchmark summaries unchanged and still valid (`audit` INFO, stamped `b15a2d4`).
* **No early implementation of parked/out-of-scope ideas.**

---

## 5. Blockers

None.

---

## 6. Required remediation for this gate

None.

---

## 7. Verdict

**PASS.** D28 does what the contract asks: CI Python is pinned to 3.11 without weakening warning
filters; all automation shell scripts are executable (`100755`); extension test dependencies are
installed before the sandbox/typecheck steps; and the four duplicate-notification cases are fixed
and covered by tests that fail on the old behaviour (architect never self-notifies, conductor
children are suppressed while standalone roles still notify, gate-loop emits one notification per
transition while preserving events, gate-watch baselines on gate rename/target change and injects
new attention once). Independent mechanical gates (audit, ruff, mypy strict, unit/contract/e2e,
integration, concurrency, tsc, workflow/sandbox tests) are green under Python 3.11. Local
`make`/`shellcheck`/npm-registry gaps are environment-only and documented for the post-merge CI
record (A8). Ready for merge: **yes**; no waiver is needed or recorded.
