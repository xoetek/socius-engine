# AUDIT_REPORT

Gate: D29
Commit: 9bf884fec11ff2bb2d92ca8b885d17a0fca165d4
Verdict: PASS
Ready for merge: yes
Waiver: none

> Round 56 — independent feature audit of `feature/d29-notify-ci` for gate **D29** (CI Windows
> green + gate-watch delivery hardening). Evidence was read from the active worktree resolved by
> `automation/workflow/gate-root.sh --status`, never from `main`'s older `AUDIT_REPORT.md`. This is
> not a cleanup gate; `CLEANUP_ANSWERS.md`/`TECH_DEBT.md` were not used as evidence. Read-only
> audit: no `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `automation/**`, `tools/**`,
> `Makefile`, DOCX, `docs/thesis/**`, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md` or
> `AUDIT_ANSWERS.md` was edited. Only this file was written and committed; nothing was merged or
> pushed and no worktree was created or removed.

**Phase (actual).** Feature audit, first round of D29. `TASKS.md` (read from `main`) carries
`Gate: D29`, `Worktree: .worktrees/d29-notify-ci`, `Branch: feature/d29-notify-ci`,
`Lifecycle: implementing` (advisory). The implementer's state is `AUDIT_ANSWERS.md` → D29-R1,
`Status: READY_FOR_AUDIT`.

---

## 1. Tree audited

| Field | Value |
|---|---|
| Worktree | `.worktrees/d29-notify-ci` (resolved by `automation/workflow/gate-root.sh --status`) |
| Branch | `feature/d29-notify-ci` (matches `TASKS.md`) |
| Audited commit (branch HEAD) | `9bf884fec11ff2bb2d92ca8b885d17a0fca165d4` |
| `main` | `d217092fca3603849dad9ca4ce8862a806606c05` — **contained** |
| Worktree state | clean before and after the audit (`git status --porcelain=v1` empty; `Clean: yes`) |
| Contract edit | `git diff main...HEAD -- docs/engineering/TASKS.md docs/engineering/BACKLOG.md` empty |
| Out-of-scope paths | `git diff main...HEAD -- src tests benchmarks world docs/thesis '*.docx' Makefile .github automation/workflow .pi/extensions/local-sandbox/lib/policy.ts` empty |

```text
$ automation/workflow/gate-root.sh --status
Gate: D29
Lifecycle: implementing
Branch: feature/d29-notify-ci
Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/d29-notify-ci
HEAD: 9bf884f
Contains main: yes
Clean: yes
Contract: /Users/marcinnisio/Repos/socius-engine/docs/engineering/TASKS.md
Evidence: /Users/marcinnisio/Repos/socius-engine/.worktrees/d29-notify-ci (...)

$ git diff --stat main...HEAD
 .pi/extensions/gate-watch.ts      |  54 +++++---
 automation/tests/test-sandbox.ts  | 176 +++++++++++++++++++++++-
 docs/engineering/AUDIT_ANSWERS.md | 276 ++++++++++++++++++++++++++++++++++++++
 3 files changed, 488 insertions(+), 18 deletions(-)
```

---

## 2. Acceptance — D29 (independently verified)

| # | Requirement | Verdict | Evidence (verified in this tree, not copied from the answers) |
|---|---|---|---|
| A1 | Windows path test fixed; cross-platform suite green | **pass (local cross-platform arm; Windows CI verifies win32 arm)** | `automation/tests/test-sandbox.ts:174-194`: the pre-existing POSIX-cwd assertion on Windows is replaced by a native `base = join(tmpdir(), "base")` relative-path check plus explicit `win32`/`posix` branches. `win32`: `expand("/tmp/base/sub", base) === join(tmpdir(), "base", "sub")`, `expand("/c/Users/me", base) === "C:\\Users\\me"`, `expand("/dev/null", base) === "NUL"`; `posix`: the same inputs resolve to absolute POSIX paths. `.pi/extensions/local-sandbox/lib/policy.ts:31-51` is unchanged and matches its documented contract (`expandPosixOnWindows` maps POSIX config paths; relative paths resolve from the supplied native `cwd`). No repo test is skipped and no CI step was removed (`git diff main...HEAD -- .github/workflows/ci.yml` empty). |
| A2 | Seen-marking on `gate_control` | **pass** | `.pi/extensions/gate-watch.ts:220-235`: every `gate_control` `execute()` (any action, including error results) calls `markCurrentEventsSeen()`; `:263-268` re-resolves the target, sets `lastEventCount` to the current events-file line count and clears `pendingAttention`. Test `automation/tests/test-sandbox.ts:1061-1146` (`gate-watch: busy events handled via gate_control are marked seen and not injected`): busy `approval_needed` buffered, `gate_control(status)` during the turn, idle → 0 messages; busy `audit_verdict`, `gate_control(resume)`, idle → 0 messages; a fresh idle `merge_ready` is injected exactly once with no handled-event content. Independently run against the old `main` watcher (`git show main:.pi/extensions/gate-watch.ts` in a temp tree), the same test fails: `AssertionError: busy attention event must be buffered, not sent — 1 !== 0`. |
| A3 | Busy-time coalescing | **pass** | `.pi/extensions/gate-watch.ts:191-192` buffers attention only in `pendingAttention`; `:275-319` (`poll`) filters `ATTENTION_EVENTS` (`:297`), pushes fresh attention (`:298`), returns without sending while busy (`:301-302`), and when idle flushes at most one combined `pi.sendMessage(..., { triggerTurn: true })` (`:303-318`, no `deliverAs`). `:247-261` preserves the target-change baseline and clears pending on target change; `:290-294` resets on truncation; `:183` still gates watching to architect/`PI_GATE_WATCH=1`. Test `automation/tests/test-sandbox.ts:1148-1219` (`gate-watch: busy attention events coalesce into one combined idle message`): busy `role_start` + `approval_needed` + `blocked` → 0 messages while busy; idle → exactly one combined message containing both attention types, not `role_start`, `triggerTurn: true`, no `deliverAs`, and still 1 after another poll. On the old `main` watcher the same test fails: `AssertionError: no followUp message per event while busy — 1 !== 0`. Preserved tests `automation/tests/test-sandbox.ts:890` (actionable only / role scope), `:980` (gate rename/target change + truncation), `:1221`,`:1280` (role-notify) all pass. |
| A4 | Existing notification tests preserved | **pass** | `bash automation/tests/test-workflow.sh` → `All workflow script tests passed.` (includes the D28 notification cases at `automation/tests/test-workflow.sh:413,425,436,446`). All preserved gate-watch/role-notify tests above pass. `role-notify.ts` and `gate-loop.sh` are untouched by the branch diff. |
| A5 | Mechanical gate | **pass, with environment-blocked external steps recorded** | `make audit` → `audit: 0 fail, 1 warn, 8 info` (only the documented DOCX mtime checkout WARN; main reports `0 fail, 0 warn, 8 info` on the same tree content, and no thesis/DOCX file changed in the branch; WORKFLOW documents this as TD-010b mtime noise). `make lint` → `All checks passed!`, `166 files already formatted`. `make typecheck` → `Success: no issues found in 47 source files`. `bash -n automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` OK. `node automation/tests/test-prompt-consistency.mjs` → `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)`. Python suite (`.venv/bin/python` = CPython 3.11.17; run from this worktree): `tests/unit tests/contract tests/e2e` → `1 failed, 350 passed`; the sole failure is the pre-existing D25 tracked-table reproducibility test (`benchmarks/results/measurement-v2.json` records `"generator": "bench/measurement_v2.py"` while current `benchmarks/harness/measurement_v2.py:156` emits `"benchmarks/harness/measurement_v2.py"`); it reproduces identically on `main` (`1 failed in 0.16s`) and none of those files changed in this branch; excluding it → `350 passed, 1 deselected`. Full `test-sandbox.ts` is blocked from the pre-existing proxy test onward by the kernel sandbox refusing a random loopback bind (`Error: listen EPERM: operation not permitted 127.0.0.1`); the notifier test also fails on this host because `~/.pi/agent/SociusNotifier.app` exists. A temp copy (repo test untouched) skipping only those environment-bound tests passed all 15 remaining tests including the 4 policy tests, both new gate-watch tests, both preserved gate-watch tests and both role-notify tests. Registry-blocked `npx tsx`/`tsc`/`npm install` (`403`/DNS failure; no cached `tsx`/`typescript`) and Docker-blocked `tests/integration` (`1 passed, 45 errors`, `localhost:2375` connection refused) and `tests/concurrency` (`6 errors`, same) are environment-only per the TASKS D29 BLOCKED clause; CI provisioned runners are the verifier. |
| A6 | Scope | **pass** | Branch diff is exactly `.pi/extensions/gate-watch.ts`, `automation/tests/test-sandbox.ts`, `docs/engineering/AUDIT_ANSWERS.md`. `policy.ts` was reviewed and left unchanged. No `src/**`, `tests/**`, `benchmarks/**`, `world/**`, `docs/thesis/**`, DOCX, `TASKS.md`, `BACKLOG.md`, `TECH_DEBT.md`, `README.md`, CI file, CI step or warning filter changed. All 12 automation shell scripts remain mode `100755`. Benchmark stamps remain valid without re-stamp: audit reports `INFO bench stamped b15a2d4...; only docs/artefacts changed since` for both summaries, and `b15a2d4` is an ancestor of HEAD. No parked/out-of-scope work (D23 branch, D30, TD-017/018/019, D26) was touched. |
| A7 | Post-merge CI verification | **post-merge handoff** | Contract-defined check on `main` after the merge push: all 10 GitHub Actions jobs, including matrix `workflow-scripts` on ubuntu/macos/windows, must conclude success; the architect records the run id/URL in the merge record, and any red job is remediation rather than a pass. Not verifiable pre-merge from this clean worktree; the Windows job is also the final verifier of the win32 branch of the updated path test (A1). Same post-merge-handoff convention as D28 A8. |

---

## 3. Commands run (in the active worktree at `9bf884f`)

| Command | Output |
|---|---|
| `make audit UV_CACHE_DIR=/tmp/d29-audit-uv` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`; WARN = DOCX mtime checkout artefact) |
| `.venv/bin/python tools/audit_repo.py` on `main` (`d217092`) | `audit: 0 fail, 0 warn, 8 info` (`rc=0`; same content, different checkout mtime) |
| `make lint UV_CACHE_DIR=/tmp/d29-audit-uv RUFF_CACHE_DIR=/tmp/d29-audit-ruff` | `All checks passed!` / `166 files already formatted` (`rc=0`) |
| `make typecheck UV_CACHE_DIR=/tmp/d29-audit-uv MYPY_CACHE_DIR=/tmp/d29-audit-mypy` | `Success: no issues found in 47 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 350 passed` (pre-existing D25 tracked-table generator-string mismatch; identical failure on `main`) |
| same with `-k 'not test_tracked_table_is_reproducible_and_labels_indistinguishable'` | `350 passed, 1 deselected` (`rc=0`) |
| `pytest tests/integration` / `pytest tests/concurrency` | environment-blocked: Docker relay `localhost:2375` connection refused (`1 passed, 45 errors` / `6 errors`) |
| `bash automation/tests/test-workflow.sh` | `All workflow script tests passed.` (`rc=0`) |
| `node automation/tests/test-prompt-consistency.mjs` | `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` (`rc=0`) |
| `bash -n automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` | `bash -n OK` |
| `node --experimental-strip-types automation/tests/test-sandbox.ts` (cached `typebox` symlinked, proxy env unset) | 4 policy tests pass, then pre-existing proxy test fails `listen EPERM: operation not permitted 127.0.0.1` (sandbox loopback bind) |
| same on temp copy skipping only environment-bound tests | `All 15 sandbox/extension tests passed.` including both new gate-watch tests, both preserved gate-watch tests, both role-notify tests |
| same new tests against old `main` `gate-watch.ts` in a temp tree | both fail: seen-marking `busy attention event must be buffered, not sent (1 !== 0)`; coalescing `no followUp message per event while busy (1 !== 0)` |
| `git diff main...HEAD --check` | empty (`rc=0`) |
| `git ls-files -s automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` | all 12 entries `100755` |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` contained) |

Environment notes (not code findings): default `make` targets initially failed to acquire a lock
under the read-only `.runtime/cache`; overriding `UV_CACHE_DIR=/tmp/d29-audit-uv` (and tool caches)
ran the exact Makefile commands successfully. The npm registry is denied by the sandbox proxy
(`curl` → CONNECT 403 / DNS failure) and no cached `tsx`/`typescript` exists, so `npx tsx`/`tsc`
could not be repeated locally; the D29 contract's BLOCKED clause applies and CI is the final
verifier. `shellcheck` is not installed locally; `bash -n` passed and the CI `shellcheck` job is
unchanged. The audit's registry probe recorded one non-blocking sandbox denial request
`A-sbx-mxup05i8-8371` (registry.npmjs.org:443, default deny) in the D29 approval queue; the
architect should answer it (deny) before running `merge-gate`, which refuses while any D29 approval
is pending. It is environment-only and not a gate finding.

---

## 4. Scope check

* **No product behaviour change:** `src/**`, `tests/**`, `benchmarks/**`, `world/**` untouched.
* **No contract edit:** `TASKS.md` and `BACKLOG.md` identical to `main`.
* **No CI weakening:** no CI job, test step or warning filter changed.
* **No benchmark change:** no results/artefact touched; stamps valid without re-stamp.
* **No thesis/DOCX change:** `docs/thesis/**` and DOCX absent from the diff.
* **No early parked/out-of-scope implementation.**

---

## 5. Blockers

None pre-merge. External environment limits (npm registry/`tsx`/`tsc`, Docker for
integration/concurrency, loopback bind in the sandboxed full sandbox run) are recorded above per
the contract's BLOCKED clause; the CI run is the final verifier. A7 (post-merge 10/10 CI) remains
the architect's post-merge check and must be recorded in the merge record.

---

## 6. Required remediation for this gate

None.

---

## 7. Verdict

**PASS.** D29 does what the contract asks: the Windows-sensitive path assertion is replaced with
platform-neutral relative-path plus explicit win32/posix mapping assertions and `policy.ts` remains
unchanged; `gate_control` execution marks current events seen and drops buffered attention for
every action; busy-time attention events are buffered and flushed as at most one combined message
when idle, preserving target-change baselines, truncation reset, ordinary-event silence and
role scope. New regression tests pass on the branch and fail on the old watcher. Mechanical gates
are green (audit `0 fail`, ruff check+format, strict mypy, unit/contract/e2e excluding one
reproduced pre-existing D25 trace-dependent failure on `main`, workflow/prompt/shell syntax,
filtered sandbox/extension tests); registry/Docker/loopback gaps are environment-only. Scope is
exactly the two tooling/test files plus evidence; no re-stamp or waiver is needed. A7 is the
architect's post-merge CI verification. Ready for merge: **yes**.
