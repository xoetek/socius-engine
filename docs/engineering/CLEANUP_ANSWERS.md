# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D28
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d28
Branch: chore/d28
Cleanup commit: 7cf50d387d3ccf54a7873dceea2e85f516534e3f
Main merge: befa731 (merged main f2890c7; contains main=yes)
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D28** (after the Round-54 feature PASS at `3cb27fd`/`603e0cb`, merge
`96f0d29`). Worktree: `.worktrees/chore-d28`, branch `chore/d28`. Current `main` (`f2890c7`,
docs-only `BACKLOG.md`/`TASKS.md`/`WORKFLOW.md` changes queued after D28) is contained in the branch
via merge commit `befa731`; `git merge-base --is-ancestor main HEAD` returns `rc=0`. The earlier
`BLOCKED` status recorded in `a9259ad` was only the read-only contract mount preventing that merge;
it is resolved and the review was re-verified on the synced tree.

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
  recorded the cleanup-D28 review decisions/evidence in `6ec13c4`; `7cf50d3` records the synced-main
  (`befa731`) re-verification. No existing TD status was changed to `approved` for deletion/refactor.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the prior cleanup-D27 evidence with this D28 review
  and final READY evidence after the main sync.
- This evidence commit records the final answers; the cleanup decision commit is `7cf50d3`.

## Why safe

The cleanup diff is documentation-only: it changes no executable code, tests, schema, public API,
dependency, benchmark artefact, thesis source or DOCX. It therefore cannot change runtime behaviour
or benchmark numbers; the D28 stamp (`b15a2d4`) remains valid and no re-stamp or waiver is needed.
All recorded candidates remain explicit `candidate` decisions for the architect; nothing ambiguous
was deleted or refactored.

## Tests / audit

Run from `.worktrees/chore-d28` on the synced tree (`befa731` contains `main` `f2890c7`) plus the
docs-only cleanup commits. GNU `make`, `shellcheck`, `vulture`, `deptry` and `pip-audit` are not
installed in this WSL environment, so the exact Makefile target commands were run with the bundled
D23 venv binaries and `PYTHONPATH="$PWD/src"` (the worktree `.venv` has no packages and the shared
`.runtime` cache is read-only).

| Command | Output |
|---|---|
| `ruff check .` | `All checks passed!` |
| `ruff format --check .` | `166 files already formatted` |
| `mypy --strict --no-incremental --cache-dir /tmp/cleanup-d28-mypy src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 47 source files` |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `350 passed, 1 skipped in 6.82s` |
| `PYTHONPATH="$PWD/src:/tmp/d27_support" D27_NEO4J_TUNNEL_PORT=7688 pytest tests/integration -o addopts="" -q -p no:cacheprovider` | `46 passed in 10.06s` |
| same env `pytest tests/concurrency -o addopts="" -q -p no:cacheprovider` | `6 passed in 11.35s` |
| `bash -n automation/workflow/*.sh automation/runtime/*.sh automation/tests/*.sh` | `bash -n` OK (`rc=0`) |
| `node automation/tests/test-prompt-consistency.mjs` | `PASS prompt templates/routing consistent (13 templates, 13 assignments, 13 short-command rows)` |
| `bash automation/tests/test-workflow.sh` | `All workflow script tests passed.` (all 23 cases, including the 4 notification-hygiene cases) |
| `npx --no-install tsc -p automation/tests/tsconfig.types.json` | `TSC OK` (`rc=0`) |
| `node <cached-tsx>/dist/cli.mjs automation/tests/test-sandbox.ts` (with inherited pi proxy env unset) | `All 19 sandbox/extension tests passed.` |
| `python tools/audit_repo.py` (`make audit` target command; GNU `make` absent) | **`audit: 0 fail, 1 warn, 8 info`** — the single WARN is the TD-010 DOCX checkout-mtime artefact, identical on `main`; both bench rows are `INFO ... stamped b15a2d4...; only docs/artefacts changed since` |
| same `tools/audit_repo.py` on `main` (`f2890c7`) | `audit: 0 fail, 1 warn, 8 info` (identical) |
| `git merge-base --is-ancestor main HEAD` | `rc=0` (`main` `f2890c7` contained via `befa731`) |
| `git diff --check` | clean |

Environment notes: the sandbox test's `allowed.invalid` proxy assertion can return 403 when the pi
session's `NODE_USE_ENV_PROXY`/`HTTP_PROXY` variables are inherited; unsetting those environment
variables (no repository change) gives the expected fail-closed behaviour and all 19 tests pass. The
worktree `node_modules` symlink to `main/node_modules` used for local TS execution was untracked and
removed before committing. No tracked file or trace/benchmark artefact was changed. `shellcheck`
remains an environment limitation recorded by the D28 audit (CI runs it).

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

CLEANUP READY — docs-only benchmark-neutral cleanup; cleanup decision commit `7cf50d3` (followed by
this evidence commit), `main` `f2890c7` contained via `befa731`. No cleanup deletion or refactor was
applied; TD-020/TD-021 record the D28 post-merge residuals already queued as D29, and
TD-014/TD-015/TD-017 remain unchanged candidates. No waiver or re-stamp is needed. Auditor can
proceed with `/audit-cleanup`.
