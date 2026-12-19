# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D28
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d28
Branch: chore/d28
Cleanup commit: 6ec13c453cf45dd4d341e3bf45437f23d540955e
Main merge: BLOCKED — branch based on 3f57eda; merge main failed at f2890c7 (read-only contract mounts; see below)
Verdict: BLOCKED
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D28** (after the Round-54 feature PASS at `3cb27fd`/`603e0cb`, merge
`96f0d29`). Worktree: `.worktrees/chore-d28`, branch `chore/d28`. The branch first fast-forwarded
over merged `main` at `3f57eda` (`git merge main`, `.vscode/tasks.json` only). While the cleanup
review ran, `main` advanced to `f2890c7` (`docs: queue D29 ... and D30 ...; document WSL push path`,
changing only `docs/engineering/BACKLOG.md`, `TASKS.md`, `WORKFLOW.md`). The required final
`git merge main` then failed because `TASKS.md`/`BACKLOG.md` are read-only bind mounts in the cleaner
role sandbox — see **Blocked** below. No content conflict occurred and no sandbox bypass was
attempted.

Scope: `docs/engineering/TECH_DEBT.md` and `docs/engineering/CLEANUP_ANSWERS.md` only. No source,
test, benchmark, generated artefact, thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), or audit file
was edited.

## Human / architect decisions

No ambiguous deletion or refactor was proposed, so no blocking approval-queue question was raised.
The merged D28 diff is clean under deterministic review and no cleanup edit was applied. New
findings are recorded as `candidate` and left untouched; existing decisions stand.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D28 diff (`96f0d29`, feature `3cb27fd`) | **no cleanup edit** | CI Python 3.11 pin (`.python-version` + `ci.yml`), executable `100755` modes for all 12 automation shell scripts, extension-test dependency order, `role-notify.ts` architect/conductor suppression, `gate-loop.sh` one-notification-per-transition logic, `gate-watch.ts` target-change baselining, new regression tests in `test-sandbox.ts` and `test-workflow.sh`, and the `WORKFLOW.md` notification note. No dead imports, unused private helpers or stale comments introduced; every added helper (`waitFor`, `eventFileFor`, fake-node capture) is called. |
| TD-014 `ScriptedAdapter.world_fixture_payload` | **candidate — unchanged** | Prior human decision: keep and hand the architect the proposition to wire it or remove it in an owning feature/API change. |
| TD-015 `ScriptedAdapter._seed` / `_event_cursor` | **candidate — unchanged** | Prior human decision: write-only private state; keep and hand the architect the proposition to implement the incremental drain/seeded-state use or remove it in the owning feature change. |
| TD-017 `src/socius_engine/simulation/scripted.py:121` | **candidate — unchanged** | Pre-existing behavioural adapter defect (`_get_observations` unpacks 3-tuple script events as 2); explicitly out of scope for D28/D29 per `TASKS.md`; needs a feature gate with an event-tick observation test. |
| TD-020 D28 known residual busy-time gate-watch follow-up | **candidate — do not change here** | `gate-watch.ts:292-296` still queues `deliverAs: "followUp"` while busy, so already-handled events can arrive after a turn. Behavioural notification UX work already queued as D29 in `TASKS.md`; not a cleanup edit. |
| TD-021 Windows path assertion in `test-sandbox.ts:176` | **candidate — do not change here** | Pre-existing Windows path-semantics test failure exposed by CI run `50480439778` once D28 installed `typebox`; D28 A8 remains outstanding and the fix is queued as D29. Not a cleanup edit. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-020 (busy-time gate-watch follow-up residual, queued
  D29) and TD-021 (pre-existing Windows `test-sandbox.ts:176` path assertion, queued D29), and
  recorded the cleanup-D28 review evidence/decisions. No existing TD status was changed to
  `approved` for deletion/refactor.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the prior cleanup-D27 evidence with this D28 review.
- Commit `6ec13c4` contains the `TECH_DEBT.md` decision record; this evidence commit records the
  answers and commit SHA.

## Why safe

The cleanup diff is documentation-only: it changes no executable code, tests, schema, public API,
dependency, benchmark artefact, thesis source or DOCX. It therefore cannot change runtime behaviour
or benchmark numbers; the D28 stamp remains valid and no re-stamp or waiver is needed. All recorded
candidates remain explicit `candidate` decisions for the architect; nothing ambiguous was deleted
or refactored.

## Tests / audit

Run from `.worktrees/chore-d28` at the merged `main` base (`3f57eda`) plus the docs-only cleanup
commit. GNU `make`, `shellcheck`, `vulture`, `deptry` and `pip-audit` are not installed in this WSL
environment, so the exact Makefile target commands were run with the bundled D23 venv binaries and
`PYTHONPATH="$PWD/src"` (the worktree `.venv` has no packages and the shared `.runtime` cache is
read-only).

| Command | Output |
|---|---|
| `ruff check .` | `All checks passed!` |
| `ruff format --check .` | `166 files already formatted` |
| `mypy --strict --no-incremental --cache-dir /tmp/cleanup-d28-mypy src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 47 source files` |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `350 passed, 1 skipped in 7.70s` |
| `bash -n automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` | `bash -n` OK (`rc=0`) |
| `node automation/tests/test-prompt-consistency.mjs` | `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` |
| `bash automation/tests/test-workflow.sh` | `All workflow script tests passed.` (all 23 cases, including the 4 notification-hygiene cases) |
| `npx --no-install tsc -p automation/tests/tsconfig.types.json` | `TSC OK` (`rc=0`) |
| `node <cached-tsx>/dist/cli.mjs automation/tests/test-sandbox.ts` (with inherited pi proxy env unset) | `All 19 sandbox/extension tests passed.` |
| `python tools/audit_repo.py` (`make audit` target command; GNU `make` absent) | **`audit: 0 fail, 1 warn, 8 info`** — the single WARN is the TD-010 DOCX checkout-mtime artefact, identical on `main`; both bench rows are `INFO ... stamped b15a2d4...; only docs/artefacts changed since` |
| same `tools/audit_repo.py` on `main` | `audit: 0 fail, 1 warn, 8 info` (identical) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` after merging `3f57eda`; **`rc=1` after `main` advanced to `f2890c7`** — the final merge is blocked (see **Blocked**) |

Environment notes: the sandbox test's `allowed.invalid` proxy assertion returns 403 when the pi
session's `NODE_USE_ENV_PROXY`/`HTTP_PROXY` variables are inherited; unsetting those environment
variables (no repository change) gives the expected 502/fail-closed behaviour and all 19 tests pass.
The worktree `node_modules` symlink to `main/node_modules` used for local TS execution is untracked
and was removed before committing. No tracked file or trace/benchmark artefact was changed.
`shellcheck` remains an environment limitation recorded by the D28 audit (CI runs it).

## Blocked — main sync (architect action required)

Command run from `.worktrees/chore-d28` after `main` advanced from `3f57eda` to `f2890c7`:

```text
$ git merge main --no-edit
error: unable to unlink old 'docs/engineering/BACKLOG.md': Device or resource busy
error: unable to unlink old 'docs/engineering/TASKS.md': Device or resource busy
Merge with strategy ort failed.
```

`git diff 3f57eda..f2890c7 --stat` (incoming diff, no code/tests/benchmarks):

```text
 docs/engineering/BACKLOG.md  | 66 ++++++++++++++++++++++++++++++-----------
 docs/engineering/TASKS.md    |  3 +-
 docs/engineering/WORKFLOW.md |  5 +++++
 3 files changed, 57 insertions(+), 17 deletions(-)
```

The cleaner bash sandbox bind-mounts `docs/engineering/TASKS.md` and
`docs/engineering/BACKLOG.md` read-only (as required by the cleaner write-scope contract), so `git
merge` cannot replace those two mount points. This is an environment/role-sandbox blocker with no
content conflict — not resolved here, because the cleaner must not edit contract files or bypass the
sandbox. Missing evidence before cleanup audit: a clean `git merge main` on `chore/d28` with
`git merge-base --is-ancestor main HEAD` rc=0 (and the resulting `Contains main: yes`), then re-run
the audit on the synced tree. The docs-only cleanup itself and all tests/audit above are complete on
the current branch (`6ec13c4` + this evidence commit); `main` `f2890c7` changes docs only, so the
existing test/audit evidence is not invalidated by the pending doc sync.

## Remaining candidates

- TD-005 — `run_tick(..., deadline_ms)` (rejected: documented interface, parked work).
- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `bench/ab_external.py::_run`.
- TD-011 — P1-5 repeat-dialogue gate (`_repeated_dialogue`, `E_REPEATED_DIALOGUE`) is unwired; needs a
  feature gate.
- TD-014 — `ScriptedAdapter.world_fixture_payload` unwired/stale docstring; keep pending architect
  decision (wire or remove in owning feature/API change).
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` write-only; keep pending architect decision.
- TD-016 — `vulture` interface noise (protocol methods, `warmup`, Pydantic `model_config`,
  `generate(**kwargs)`); rejected, no change.
- TD-017 — `ScriptedAdapter._get_observations` event-tick unpack bug and strict-mypy failure; needs a
  feature gate (behavioural fix + event-tick observation test).
- TD-020 — `gate-watch.ts` busy-time `followUp` still queues follow-ups for already-handled attention
  events; queued as D29 (behavioural notification UX change).
- TD-021 — `test-sandbox.ts:176` Windows path assertion fails CI `workflow-scripts (windows-latest)`;
  queued as D29 (test/path-semantics remediation, D28 A8 still outstanding).

## Handoff

CLEANUP BLOCKED — architect decision required. Docs-only benchmark-neutral cleanup is complete and
committed (`6ec13c4` decisions + this evidence commit), with no cleanup deletion/refactor applied;
TD-020/TD-021 record the D28 post-merge residuals already queued as D29, and TD-014/TD-015/TD-017
remain unchanged candidates. The only blocker is syncing current `main` (`f2890c7`) into
`chore/d28`, which failed because the cleaner sandbox mounts `docs/engineering/TASKS.md` and
`docs/engineering/BACKLOG.md` read-only. Architect: merge `main` into `chore/d28` from a context that
can update those contract files (or confirm another route), verify `Contains main: yes`, then hand
to the auditor for `/audit-cleanup`; no waiver or re-stamp is needed.
