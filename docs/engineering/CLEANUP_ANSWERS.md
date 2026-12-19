# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D29
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d29
Branch: chore/d29
Cleanup commit: a837b45e65db0316cc40a26617f66f84d3f5d5fd
Main merge: BLOCKED — branch based on da80ce7; git merge main failed at 1076acf (cleaner sandbox denyWrite on docs/engineering/TASKS.md and docs/engineering/BACKLOG.md)
Verdict: BLOCKED
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D29** (after the Round-56 feature PASS at `9bf884f`/`6448279`, merge
`da80ce7`). Worktree `.worktrees/chore-d29`, branch `chore/d29`. Current `main` advanced to `1076acf`
(D29 merge record + cleanup-D29 opening; it changes only `.vscode/tasks.json`,
`docs/engineering/TASKS.md`, and `docs/engineering/BACKLOG.md`). The required `git merge main` updated
`.vscode/tasks.json`, then failed with `unable to unlink old 'docs/engineering/BACKLOG.md': Operation
not permitted` and the same for `TASKS.md`, because the cleaner sandbox `filesystem.denyWrite`
protects those contract files. There is no content conflict; no sandbox bypass was attempted, and
`.vscode/tasks.json` was restored to the branch HEAD. `git merge-base --is-ancestor main HEAD`
therefore still returns `rc=1` (`Contains main: no`). The architect must perform the `main` sync or
re-run the cleaner on a synced tree before the cleanup audit (same path as cleanup-D28 `a9259ad` →
`befa731`).

Scope of this pass: `docs/engineering/TECH_DEBT.md` and `docs/engineering/CLEANUP_ANSWERS.md` only.
No source, test, benchmark, generated artefact, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), or
audit file was edited.

## Human / architect decisions

No ambiguous deletion or refactor was proposed, so no blocking approval-queue question was raised.
The merged D29 diff is clean under deterministic review and no cleanup code edit was applied. TD-020
and TD-021 are resolved by merged D29; new TD-022 is recorded as a `candidate` and left untouched.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D29 diff (`da80ce7`, code `9bf884f`) | **no cleanup edit** | `.pi/extensions/gate-watch.ts` adds `pendingAttention` and `markCurrentEventsSeen()`; every added variable/helper is read/called, and the seen-marking, busy buffering, idle combined flush, target-change baseline and truncation reset are covered by the two new regression tests. `automation/tests/test-sandbox.ts` adds the platform-neutral + win32/posix `expand` assertions and those two tests; the new `resolve` import is used. No dead imports, unused private helpers or stale comments introduced. |
| TD-020 busy-time gate-watch follow-up | **done via merged D29** | `gate-watch.ts:222-229,263-268,300-318` marks events seen on every `gate_control` action and buffers/flushes attention once when idle; tests at `test-sandbox.ts:1061,1148` pass and fail on the old watcher per Round 56. |
| TD-021 Windows path assertion | **done via merged D29** | `test-sandbox.ts:174-194` uses a native `join(tmpdir(), "base")` plus explicit win32/posix branches; local policy test passes. Post-merge 10/10 CI confirmation remains the architect's A7 check (`TASKS.md` still says NOT YET VERIFIED). |
| TD-022 always-true `action !== "wait"` condition in `gate-watch.ts:178` | **candidate — unchanged** | Pre-existing outside the merged D29 diff: `GATE_ACTIONS` (`:128`) excludes `"wait"` and the tool rejects unknown actions before that line (`:141-149`), while `gate-supervisor.mjs:416` still supports a CLI `wait` command. May be reserved for a future `gate_control(wait)` action; needs architect decision before removal. |
| TD-014 `ScriptedAdapter.world_fixture_payload` | **candidate — unchanged** | Prior human decision: keep and hand the architect the proposition to wire it or remove it in an owning feature/API change. |
| TD-015 `ScriptedAdapter._seed` / `_event_cursor` | **candidate — unchanged** | Prior human decision: write-only private state; keep and hand the architect the proposition to implement the incremental drain/seeded-state use or remove it in the owning feature change. |
| TD-017 `src/socius_engine/simulation/scripted.py:121` | **candidate — unchanged** | Pre-existing behavioural adapter defect (`_get_observations` unpacks 3-tuple script events as 2); explicitly out of scope for cleanup-D29 per `TASKS.md`; needs a feature gate with an event-tick observation test. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: marked **TD-020** and **TD-021** `done` with the merged D29
  evidence; added **TD-022** (always-true `action !== "wait"` condition, `candidate`) and the
  cleanup-D29 review record. No existing TD was changed to `approved` for deletion/refactor.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the prior cleanup-D28 evidence with this D29 review
  and BLOCKED handoff.
- No source, test, benchmark, generated artefact, thesis/DOCX, contract or audit file was changed.

## Why safe

The cleanup diff is documentation-only: it changes no executable code, tests, schema, public API,
dependency, benchmark artefact, thesis source or DOCX. It therefore cannot change runtime behaviour
or benchmark numbers; the stamp `b15a2d4` remains valid (`tools/audit_repo.py` reports both bench rows
as `INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. The only new
candidate (TD-022) is recorded, not deleted or refactored.

## Tests / audit

Run in `.worktrees/chore-d29` on branch base `da80ce7` (main sync blocked; see below). `.venv/bin`
provides Python 3.11.17, ruff 0.17.1, mypy and pytest. `make` targets were run with temp cache dirs
because the worktree `.runtime` symlink resolves outside the sandbox `allowWrite`:
`make audit UV_CACHE_DIR=/tmp/cleanup-d29-uv`,
`make lint UV_CACHE_DIR=/tmp/cleanup-d29-uv RUFF_CACHE_DIR=/tmp/cleanup-d29-ruff`,
`make typecheck UV_CACHE_DIR=/tmp/cleanup-d29-uv MYPY_CACHE_DIR=/tmp/cleanup-d29-mypy`.

| Command | Output |
|---|---|
| `make lint UV_CACHE_DIR=/tmp/cleanup-d29-uv RUFF_CACHE_DIR=/tmp/cleanup-d29-ruff` | `All checks passed!` / `166 files already formatted` (`rc=0`) |
| `make typecheck UV_CACHE_DIR=/tmp/cleanup-d29-uv MYPY_CACHE_DIR=/tmp/cleanup-d29-mypy` | `Success: no issues found in 47 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1 failed, 350 passed`; sole failure is the pre-existing D25 `test_tracked_table_is_reproducible_and_labels_indistinguishable` generator-string mismatch (`bench/measurement_v2.py` vs `benchmarks/harness/measurement_v2.py`), reproduced identically on `main`/D29 audit (Round 56) |
| same with `-k 'not test_tracked_table_is_reproducible_and_labels_indistinguishable'` | `350 passed, 1 deselected` |
| same env `pytest tests/integration -o addopts="" -q -p no:cacheprovider` | `1 passed, 45 errors` — Docker relay unavailable (`docker` error loading config / no daemon in sandbox), same environment-only block recorded by D29 audit |
| `bash automation/tests/test-workflow.sh` | `All workflow script tests passed.` (all cases, including notification cases) |
| `node automation/tests/test-prompt-consistency.mjs` | `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` |
| `bash -n automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` | `bash -n` OK (`rc=0`) |
| filtered `node --experimental-strip-types` run of `automation/tests/test-sandbox.ts` with a temporary `typebox` stub in a temp copy (environment-bound proxy/Seatbelt/bwrap/subagents/notifier/headless blocks wrapped out; repo files untouched, temp copy and stub removed) | `All 10 sandbox/extension tests passed.` — 4 policy (`expand`/path basics, symlink/config walk-up, deny patterns, Windows separators), 4 gate-watch (actionable/role scope, rename baseline, busy seen-marking, busy coalescing), 2 role-notify |
| `make audit UV_CACHE_DIR=/tmp/cleanup-d29-uv` | **`audit: 0 fail, 1 warn, 8 info`** — WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO ... stamped b15a2d4...; only docs/artefacts changed since` |
| `.venv/bin/python tools/audit_repo.py` | `audit: 0 fail, 1 warn, 8 info` (same) |
| `git diff --check` | clean |
| `git merge main` | **FAILED** (see Blocked below) |
| `git merge-base --is-ancestor main HEAD` | `rc=1` (`main` `1076acf` not contained) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv` and the
registry/network is denied by the sandbox (`registry.npmjs.org` requests were denied by the architect
in the D29 queue), so no `tsx`/`tsc`/`typebox` install was possible locally; the filtered sandbox run
used a temp stub only to execute the changed tests, and the full `tsc`/Windows/ubuntu/macOS suite
verification remains the CI `workflow-scripts` job per D29 A7. `shellcheck` is not installed
locally (`bash -n` passed; CI runs shellcheck).

## Blocked

The required final main sync could not complete in the cleaner sandbox:

```text
$ git merge main
error: unable to unlink old 'docs/engineering/BACKLOG.md': Operation not permitted
error: unable to unlink old 'docs/engineering/TASKS.md': Operation not permitted
Updating da80ce7..1076acf
```

No content conflict existed; the failure is the cleaner `.pi/local-sandbox.json`
`filesystem.denyWrite` protecting `docs/engineering/TASKS.md` and `docs/engineering/BACKLOG.md`.
`automation/workflow/gate-root.sh --status` still reports `Contains main: no`. Missing evidence: a
merge commit on `chore/d29` containing `main` `1076acf` (or re-run of the cleaner after the architect
syncs `main`), clean tree, and then `Verdict: READY` with the synced merge SHA. No waiver is
requested; this is a sandbox/architect-sync blocker, not a code or benchmark issue.

## Remaining candidates

- TD-005 — `run_tick(..., deadline_ms)` (rejected: documented interface, parked work).
- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `bench/ab_external.py::_run`.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation (not a repo finding).
- TD-011 — P1-5 repeat-dialogue gate (`_repeated_dialogue`, `E_REPEATED_DIALOGUE`) is unwired; needs a
  feature gate.
- TD-014 — `ScriptedAdapter.world_fixture_payload` unwired/stale docstring; keep pending architect
  decision (wire or remove in owning feature/API change).
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` write-only; keep pending architect decision.
- TD-016 — `vulture` interface noise (protocol methods, `warmup`, Pydantic `model_config`,
  `generate(**kwargs)`); rejected, no change.
- TD-017 — `ScriptedAdapter._get_observations` event-tick unpack bug and strict-mypy failure; needs a
  feature gate (behavioural fix + event-tick observation test).
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition; candidate, left unchanged
  pending architect decision.

## Handoff

CLEANUP BLOCKED — architect decision required. The D29 cleanup review is complete and docs-only
(TD-020/TD-021 marked done via merged D29; TD-022 added as candidate; no code changed), and the
branch is committed on `a837b45e65db0316cc40a26617f66f84d3f5d5fd` (this evidence commit records the
SHA). The required main sync (`main` `1076acf`) is blocked only by the cleaner
sandbox denyWrite on `docs/engineering/TASKS.md`/`BACKLOG.md`; after the architect syncs `main` into
`chore/d29`, update this file's `Main merge` to the sync commit and `Verdict: READY` and proceed to
`/audit-cleanup`. No waiver, code change or benchmark re-stamp is needed.
