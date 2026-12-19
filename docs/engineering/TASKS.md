# TASKS — active work contract

This file is the active work contract. The **architect** owns it and the **auditor** verifies it; the implementer must not edit it. If a requirement is wrong or impossible, say so in `docs/engineering/AUDIT_ANSWERS.md` and the architect will reconcile it. Ownership and the full loop are in [`docs/engineering/WORKFLOW.md`](WORKFLOW.md).

**Evidence format for every task:** claim + `file:line` + test name + the command you ran and its output. "Implemented" without a test that fails if the code is removed is not accepted. One commit per gate that contains the whole gate (code, tests, evidence, thesis), README status row updated in it. History is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md); do not append per-round narrative here.

Status: **all required gates accepted (M0–M9)**; submission artefact `v1.0-thesis`. P0-2 event injection (Round 31, `4386cac`). X2 (Round 41, merged `5b49a3e`); cleanup-X2 (`79374c5`); **D16** (Round 44, `99ef2b2`) — no measured repair-rate improvement; **D20** (Round 46, `a4c1d2a`) — classes classified, repeat gate wired, degeneracy not improved; **D21** (Round 48, `5e1d837`) — `rationale` advertised once, ambiguity moved not eliminated; **D25** (Round 49, `1bfdbb6`) — the instruments are now honest and they say **no run has ever changed the world**; **D23** (Round 51, `3ca01b5`) — accepted as an honestly reported **negative result**, **not merged** per A15 (`merge nothing`); **D27** (Round 52, merged `8610093`; cleanup-D27 Round 53, merged `ce06d95`) — benchmark/test runtime: shared async driver factory, one-row bench 5.2 s (was 49.6 s), re-stamp 8.8 min with 0 deterministic-column diffs; full records in `archive/TASKS-HISTORY.md`. Optional post-submission extension: **X1**. **Active gate: D28 — CI green and notification hygiene.** **D28 round labels:** `D28-R1`, `D28-R2`, … in `AUDIT_ANSWERS.md`; do not reuse the auditor's `Round N` namespace.

Gate: D28
Worktree: .worktrees/d28-ci-notify
Branch: feature/d28-ci-notify
Contract root: main (this file and BACKLOG.md)
Evidence root: .worktrees/d28-ci-notify (AUDIT_ANSWERS.md, AUDIT_REPORT.md)
Lifecycle: implementing
Baseline: none — CI/tooling/notification-only gate; no product behaviour, benchmark or provider-arm change. D23's retained branch is untouched; D29 is queued in `BACKLOG.md`.

---

# D28 (active) — CI green and notification hygiene

Two small pre-D29 fixes requested by the human owner: every push to `main` currently fails 6 of the 10
CI jobs and emails failure notices, and the role/gate notifications duplicate after a role finishes.

## Where this gate starts (measured on `main` at `3e1eef5`, GitHub Actions run `50477901475`)

| CI job | Result | Cause (from the run logs) |
|---|---|---|
| `unit`, `integration`, `concurrency` | fail (8–11 s) | GitHub runner selects **Python 3.14** for `uv sync --frozen` (`requires-python >=3.11`), and importing `neo4j` under 3.14 raises `DeprecationWarning: 'asyncio.iscoroutinefunction' is deprecated` inside `tests/conftest.py:23 -> graph/connection.py:12 -> neo4j`; `pyproject.toml` sets `filterwarnings = ["error"]`, so pytest aborts at conftest import |
| `workflow-scripts` (ubuntu, macos) | fail (6–14 s) | `automation/tests/test-workflow.sh:293`: direct execution of `automation/workflow/run-role.sh` → `Permission denied`; the file has git mode **100644** (committed from Windows), so Linux/macOS checkouts lack `+x` |
| `workflow-scripts` (windows) | fail (~1 m) | `npx --yes tsx automation/tests/test-sandbox.ts` → `Cannot find module 'typebox'` from `.pi/extensions/gate-watch.ts`; `typebox` is only installed later in the strict-TypeScript step |
| `lint`, `typecheck`, `shellcheck`, `audit` | pass | — |

Duplicate-notification findings (read from the tree, reproduces in the D23/D27 sessions):

1. `.pi/extensions/role-notify.ts` fires on `agent_settled` for the interactive `PI_ROLE=architect`
   session on **every** architect response, with the hardcoded text `architect: gate ready for review`
   (it means "architect turn finished", not gate status), and fires again after each gate-watch
   injection.
2. Conductor-spawned roles notify twice for the same finish: `role-notify.ts` sends
   `implementer/auditor/cleaner` ("implementation pass finished" / "audit verdict written" / "cleanup
   pass finished") and `gate-loop.sh` separately sends its own `notify` for the audit verdict / cleanup
   ready / merge ready / blocked state.
3. `gate-loop.sh` sends two notifications for one auditor PASS: `notify "socius-engine: audit PASS"`
   (`gate-loop.sh:474`) and then, on the next iteration, `notify "socius-engine: merge ready"`
   (`gate-loop.sh:370`); a PASS with `ready=no` sends `audit PASS` then `gate blocked`.
4. `.pi/extensions/gate-watch.ts` resets `lastEventCount = 0` whenever the `Gate:` string in `TASKS.md`
   changes (`if (gate !== previousGate) lastEventCount = 0`). A gate rename/re-read (e.g.
   `D27` → `cleanup-D27`, or a transient header text) replays the whole `events.jsonl` attention history
   and re-injects old `scope_violation` / `audit_verdict` / `merge_ready` messages.

## D28-T1. Pin CI Python to 3.11

Add a repository `.python-version` with `3.11` so `uv` selects the interpreter this project is tested on
(3.11.x; mypy already targets 3.11). In `.github/workflows/ci.yml`, make every Python job (`lint`,
`typecheck`, `unit`, `integration`, `concurrency`) run `uv sync --frozen`/`uv run` under Python 3.11
(e.g. `astral-sh/setup-uv` with `python-version: "3.11"` and/or `UV_PYTHON: "3.11"`). Do **not** relax
`filterwarnings` or drop tests to hide 3.14 behaviour; the supported interpreter is 3.11.

## D28-T2. Executable git modes for automation shell scripts

Fix the git index mode so scripts invoked directly are executable on Linux/macOS checkouts:
`git update-index --chmod=+x automation/workflow/run-role.sh` and make all
`automation/workflow/*.sh`, `automation/runtime/*.sh`, `automation/tests/*.sh` consistent (`100755`).
`test-workflow.sh:293` must be able to execute `run-role.sh` directly. Script contents change only if
needed for the tests; the mode fix is the requirement.

## D28-T3. Install extension test dependencies before the sandbox/extension tests

In `.github/workflows/ci.yml` `workflow-scripts`, ensure `typebox` (and the other npm deps used by the
typecheck step: `typescript@7.1.2`, `@types/node@26.6.12`, `typebox@1.3.27`) is installed **before**
`npx --yes tsx automation/tests/test-sandbox.ts` (and before the `esbuild`/`tsc` steps), without adding a
tracked `package-lock.json` or leaving `node_modules` tracked. Keep the existing test steps; do not
delete or skip them. If a root `package.json` is the cleanest way to make local `make test-sandbox` and
CI agree, it is allowed (add `private: true` and pin the dev deps), but `node_modules/` stays ignored.

## D28-T4. One notification per event; no replay; no architect self-notify

1. `role-notify.ts`: never notify for the `architect` role (remove/repair the misleading
   `gate ready for review` architect entry); keep real notifications for standalone
   `implementer`/`auditor`/`cleaner` sessions.
2. Single source under the conductor: when `gate-loop.sh` launches `run-role.sh`, mark the child session
   (e.g. export `PI_CONDUCTOR=1` on that invocation) and have `role-notify.ts` suppress its
   OS/UI notification when `PI_CONDUCTOR=1`; conductor-driven notifications stay in `gate-loop.sh` /
   `gate-watch.ts`, so one transition produces one notification. Standalone role sessions still notify.
3. `gate-loop.sh`: at most one notification per transition. A PASS that becomes `merge-ready` must
   notify once (not `audit PASS` + `merge ready`); a PASS with `ready=no` that becomes `blocked` must
   notify once; FAIL/PARTIAL remediation still notifies once; `cleanup READY` still notifies once.
   Events emitted (`audit_verdict`, `merge_ready`, `blocked`, ...) must remain unchanged.
4. `gate-watch.ts`: never replay historical attention events when the `Gate:` string changes/renames or
   when the events file target changes; baseline `lastEventCount` to the current file length on target
   change (and on session_start, as today), reset only when the file is truncated. Genuinely new
   attention events are still injected once; ordinary events stay silent; non-architect roles do not
   watch.

## Acceptance (binding)

| # | Requirement | Evidence |
|---|---|---|
| A1 | CI Python pinned to 3.11 | `.python-version` contains `3.11`; `.github/workflows/ci.yml` Python jobs use 3.11; `pyproject.toml` `filterwarnings` unchanged; local `tests/unit`, `tests/integration` (env-only tunnel allowed), `tests/concurrency` pass under Python 3.11 with commands + outputs recorded |
| A2 | Executable script modes | `git ls-files -s automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` shows `100755` for every shell script invoked directly (at minimum `run-role.sh`); `bash automation/tests/test-workflow.sh` passes including the `line 293` direct-execution case |
| A3 | workflow-scripts dependency order | `.github/workflows/ci.yml` installs `typebox` (and `typescript`/`@types/node`) before `test-sandbox.ts`; `node automation/tests/test-prompt-consistency.mjs`, `bash automation/tests/test-workflow.sh` and extension typecheck pass locally; the exact commands are recorded (if the local sandbox cannot fetch npm packages, record what was verified and mark the registry-dependent step for the CI run) |
| A4 | Notification regressions covered by tests | automated tests prove: architect role produces no notification; `PI_CONDUCTOR=1` suppresses role-notify while a standalone role still notifies; gate-loop sends one notification per transition (PASS→merge-ready, PASS→blocked, FAIL, cleanup READY); gate-watch does not replay attention events after a gate rename/target change and still injects a new attention event once. Tests live in `.pi`/`automation` test suites and fail if the fixes are removed |
| A5 | Mechanical gate | `ruff check .` + `ruff format --check .`, `mypy --strict` on the CI typecheck paths, `pytest tests/unit tests/contract tests/e2e`, `pytest tests/integration`, `pytest tests/concurrency` (Python 3.11), `shellcheck -S error automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh`, `npx tsc -p automation/tests/tsconfig.types.json` (with deps installed), `python3 tools/audit_repo.py` 0 fail |
| A6 | Scope | only `.github/workflows/ci.yml`, `.python-version`, `automation/**` scripts/tests, `.pi/extensions/role-notify.ts`, `.pi/extensions/gate-watch.ts`, plus `Makefile`/`docs/engineering/WORKFLOW.md` if required; **no** `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX or contract edits; benchmark stamps remain valid without a re-stamp |
| A7 | Honest scope | changes are CI/notification tooling only; no product/behaviour/measurement claim; no test step, check or warning filter weakened; no CI job removed |
| A8 | Post-merge CI verification | after the merge push, all 10 jobs on `main` (including `workflow-scripts` on ubuntu/macos/windows and the three Python test jobs) conclude success; the architect records the run id/URL in the merge record (if any job is red, treat it as remediation, not a pass) |

**BLOCKED, not FAIL, when:** the implementer environment cannot reach the npm registry to install the
extension-test packages; record the exact missing step and continue with every static/local check.

## Evidence format (binding for D28)

```text
claim
file:line
test name
command + output
```

Plus the CI job failure excerpts that motivated T1–T3 and the notification reproduction notes for T4.

## Out of scope (explicit)

- D23/D29 agency work, the retained `feature/d23-settleable-debt` branch, **TD-017** (`scripted.py:121`
  pre-existing unpack/mypy defect), **TD-018** (worktree `.venv` provisioning / per-platform uv cache),
  **TD-019** (`check-role-scope` false positive), D26 sampling probe.
- No changes to workflow semantics beyond notification dedupe/replay/pinning the interpreter/modes/deps;
  no weakening of `make audit`, shellcheck, ruff, mypy, pytest warnings, or CI checks.
- No branch-protection changes; no force-push; no post-merge audit.

## Definition of done

A1–A8 hold; CI on `main` is fully green after the merge push; the notification fixes are covered by
tests that fail when removed; `make audit` 0 fail; the auditor's PASS is the only thing that closes D28.

## Gate history index

Full text (acceptance and merge records, D27/cleanup-D27, D23, D25, D21, D20, D16, the X2/X1 gates,
M9–M4) is in [`archive/TASKS-HISTORY.md`](archive/TASKS-HISTORY.md). This table is the index; it is not
a contract.

| Gate | Verdict round | Outcome | Where |
|---|---|---|---|
| M4 inference client (API-only) | Round 10 | accepted | archive |
| M5 turn pipeline, S2 endpoint | Round 13 | accepted | archive |
| M6 activation, batching, scale, CI | Round 16 | accepted | archive |
| M7 replay, view, 50-tick evidence | Round 18 | accepted | archive |
| M8 consistency checker, baselines, matrix | Round 23 | accepted | archive |
| M9 submission readiness | Round 25 | accepted | archive |
| X1 external provider pilot | Round 26 | delivered post-submission; archived | archive |
| X2 narrator + repair A/B | Rounds 30–41 | accepted; merged `5b49a3e` | archive |
| cleanup-X2 | cleanup audits 1–2 | accepted; merged `79374c5` | archive |
| D16 decision-envelope normalisation | Round 44 | accepted; merged `99ef2b2` — no measured improvement | archive |
| D20 technical soundness | Round 46 | accepted; merged `a4c1d2a` — classes classified, degeneracy not improved | archive |
| D21 prompt-contract clarity | Round 48 | accepted; merged `5e1d837` — mechanism confirmed, ambiguity moved | archive |
| D25 measurement honesty | Round 49 | accepted; merged `1bfdbb6` — **no run ever changed the world**; A13 review gap | archive |
| D23 settleable debt | Round 51 | accepted as **negative result; not merged** (A15 `merge nothing`) | archive |
| D27 benchmark/test runtime | Round 52 | accepted; merged `8610093` — one-row bench 5.2 s (was 49.6 s), re-stamp 8.8 min, 0 deterministic-column diffs | archive |
| cleanup-D27 | cleanup Round 53 | accepted; merged `ce06d95` — docs-only cleanup (TD-017 candidate), benchmark-neutral | archive |
| **D28 CI green + notification hygiene** | — | **active, this file** | — |

Round numbers are not contiguous and the archive is not a substitute for `AUDIT_REPORT.md`; when they
disagree, the audit log wins.
