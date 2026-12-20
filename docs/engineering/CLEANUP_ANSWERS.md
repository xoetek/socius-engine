# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D44
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d44
Branch: chore/d44
Branch base: e16f54c (D44 merge 15a9653 + merge record 64f0704 + main update; current main)
Cleanup commit: 8cc3dd4bce097fca41c5a8a0405a8c43ac604f98
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D44** (after the Round-85 feature PASS at `26b67c5`/`2b046b7`,
implementation `0b6ac81`, merge `15a9653`). Worktree `.worktrees/chore-d44`, branch `chore/d44`,
based on current `main` (`e16f54c`, which contains the D44 merge record `64f0704` and opens
cleanup-D44). `automation/workflow/gate-root.sh --status` reports `Gate: D44`,
`Lifecycle: cleanup`, `Branch: chore/d44`, `Worktree: .worktrees/chore-d44`,
`Contains main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD` returns `rc=0` and
`git merge main` reports `Already up to date.` No source, test, benchmark, generated artefact,
thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or
`AUDIT_REPORT.md` file was edited.

The merged D44 diff (`15a9653^1..15a9653`, feature audited Round-85 PASS at `26b67c5`/`2b046b7`,
implementation `0b6ac81`) adds the deterministic day clock and daily plans: pure
`domain/day_clock.py` (`day_for`/`phase_for`/`phase_window`, `plan_daily_task`, `FixtureRefs`,
`DailyPlan`, `is_open_planner_task`), the mandatory `DZIEN` prompt line in `context_builder.py`,
`T15_create_task.cypher` plus `Writer._create_task_params`/typed validation and unknown-assignee
refusal (`writer.py`), the day-boundary planner hook in `tick_engine.py`
(`planner`/`planner-worker`, `strict_graph_version`, `planner_errors`), D44 unit/storage/tick
tests, real-Neo4j planner integration tests, re-stamped mock summaries and the recorded
`ab-armB-d44-base`/`ab-armB-d44` provider pair.

## Clarification / architect decisions

No source deletion or behavioural refactor was proposed or applied for this cleanup: the merged
D44 diff is clean under `ruff check`, `ruff format --check`, strict `mypy`, `rg` symbol/placeholder
inspection and source/AST reading, with no dead imports or unused private helpers introduced. Two
new D44-adjacent observations are recorded as `candidate` rather than edited; no delete/refactor
approval was requested because the cleanup delta is register/evidence-only.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D44 diff (`15a9653`, feature `0b6ac81`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; every new production helper/constant is referenced or test-pinned; the only test-only helper (`phase_window`) is explicitly required by `TASKS.md` D44-T1. |
| TD-047 `writer._params` unused `"task_id"` optional binding | **candidate — not deleted** | D44 added `"task_id"` to the optional-binding tuple at `writer.py:417`, but no write template references `$task_id` (the other 21 optional names all do). Removing one tuple entry is benchmark-neutral but is a source edit outside the docs-only cleanup scope; needs explicit architect/human approval or the next code gate. |
| TD-048 misleading same-name `_OPEN_TASK_STATUSES` constants | **candidate — not renamed** | `tick_engine.py:67` names a six-status tuple used to fetch all tasks for existing-key counting, while `day_clock.py:44` is a three-status frozenset of open planner tasks. Naming/maintenance ambiguity only; a rename is a source-only refactor outside this docs-only cleanup. |
| TD-005, TD-034, TD-035, TD-036, TD-040 | **line references refreshed only** | D44 shifted `tick_engine.py` (`run_tick` `:121` → `:140`, observation `event_id` `:142` → `:161`), `context_builder.py` (`_authorised` `:192-198` → `:195-201`, belief fallback `:220-222` → `:223-225`, test call `:278` → `:282`) and `writer.py` (`_change_relation_params` `:236-265` → `:243-272`); statuses stand. |
| TD-005/TD-008/TD-009/TD-010/TD-014/TD-015/TD-016/TD-022/TD-030/TD-031/TD-032/TD-033/TD-037/TD-038/TD-039/TD-041/TD-042/TD-043/TD-044/TD-045/TD-046 | **unchanged** | Prior decisions stand; none is touched by D44 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-047 (unused `task_id` optional binding in
  `writer._params`) and TD-048 (misleading same-name `_OPEN_TASK_STATUSES` constants), both
  `candidate`; refreshed TD-005, TD-034, TD-035, TD-036 and TD-040 line references for D44-shifted
  lines; appended the cleanup-D44 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the stale cleanup-D43 handoff with this
  cleanup-D44 review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp
`0b6ac813ec8cd277e8dba1289c1c644b10bb1937` remains valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-047/TD-048
record non-blocking candidates without touching `src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d44` on the D44 merge base (`e16f54c`, `main`). `.venv/bin` provides
Python 3.11.17, ruff, mypy and pytest.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `201 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d44-clean-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `815 passed in 4.28s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 0b6ac813ec8cd277e8dba1289c1c644b10bb1937; only docs/artefacts changed since ...` |
| `git -c core.whitespace=cr-at-eol diff --check 15a9653^1 15a9653` | clean (`rc=0`; the CSV files keep the repository's existing CRLF convention) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv`, so they were
not run; `rg`, AST symbol inspection and source reading of the merged D44 diff found no dead
imports, unused new helpers or stale comments beyond TD-047/TD-048. No Python code changed, so
integration/concurrency were not re-run; the Round-85 feature audit already ran the same tree's
`121 passed` integration+concurrency suite green against real Neo4j 5.26 and CI remains verifier.
`make audit` is `0 fail` with only the documented DOCX checkout-mtime WARN.

## Remaining candidates

- TD-005 — `tick_engine.py:140` `run_tick(..., deadline_ms)` (rejected: documented interface, parked
  work).
- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-009 — `TraceWriter` not closed on the error path in `benchmarks/harness/ab_external.py::_run`.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation (not a repo finding).
- TD-014 — `ScriptedAdapter.world_fixture_payload` (`scripted.py:265-270`) still has no production
  caller/stale docstring; keep pending architect decision.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` (`scripted.py:158,161,167,169`) write-only;
  keep pending architect decision.
- TD-016 — `vulture` interface noise (protocol methods, `warmup`, Pydantic `model_config`,
  `generate(**kwargs)`); rejected, no change.
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition; candidate, left unchanged
  pending architect decision.
- TD-030 — `gatekeeper.py:220-221` `_current_location` docstring parenthetical incomplete after
  D30's `_give_recipient` call; candidate, left unchanged pending a code gate.
- TD-031 — `synthesizer.py:336-337` unreachable guard in private `_commit_outcome`; candidate, left
  unchanged (behaviour-preserving dead-branch deletion needs approval or next code gate).
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` module header lists only A1–A4, omits the
  T7/A8 sections in the same file; candidate, test-docstring-only edit deferred.
- TD-033 — `gatekeeper.py:215-217` final `TurnRejected(E_UNSUPPORTED_KIND)` fallback in
  `_base_actions` is unreachable for validated decisions; candidate, source/type change deferred to
  a future code gate.
- TD-034 — `context_builder.py:195-201` `_authorised` now test-only after D36; candidate,
  source/test change deferred.
- TD-035 — `turn.py:527` / `tick_engine.py:161` observation key uses random UUID for same-tick
  tie-break; candidate, behavioural prompt-ordering fix deferred.
- TD-036 — `context_builder.py:223-225` missing-`learned_tick` default differs from Cypher;
  candidate, code-gate decision deferred.
- TD-037 — `validators.py:65-70` unreachable secondary kind guard in `memory_proposal_rejection`;
  candidate, left unchanged pending architect decision or code gate.
- TD-038 — `synthesizer.py:421` unreachable final `E_UNSUPPORTED_KIND` fallback in
  `validated_actions_for`; candidate, source/type change deferred to a future code/type gate.
- TD-039 — `synthesizer.py:239` slightly stale S2 commit comment after D38 kind dispatch; candidate,
  comment-only `src/` edit deferred to the next code gate.
- TD-040 — `synthesizer.py:348-385` / `writer.py:243-272` duplicated relationship-delta validation;
  candidate, intentional two-layer R7 hardening, no refactor applied.
- TD-041 — `tests/integration/test_d39_character.py:196,286` unused `repo` local + tautological
  assert in the T2 test; candidate, test-only cleanup deferred.
- TD-042 — `tests/integration/test_d39_character.py:1-7` test-module header omits the T1 test later
  in the same file; candidate, test-docstring-only edit deferred.
- TD-043 — `graph/repository.py:194-205` + `read/neighbours_s2.cypher` dead reader; candidate,
  public method + registered query, deletion deferred.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py`,
  `orchestrator/conflict_suite.py`; candidate, documented D37 exceptions for a future code gate.
- TD-045 — `gatekeeper.py:94,105-112` `to_validated_actions(..., dropped=None)` silently discards
  drop-eligible proposals when no sink is supplied; candidate, API/behaviour decision deferred.
- TD-046 — `validators.py:44-77,324-336` stale `E_PREDICATE_NOT_ALLOWED` repair-hint wording /
  unused hint data on the D43 drop path; candidate, source-string/API refinement deferred.
- TD-047 — `writer.py:417` unused `"task_id"` optional binding in `_params`; candidate, source
  deletion deferred to explicit approval or next code gate.
- TD-048 — `tick_engine.py:67,614` / `day_clock.py:44,254` misleading same-name
  `_OPEN_TASK_STATUSES` constants; candidate, source rename deferred.

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `main` (`e16f54c`; branch `chore/d44`),
cleanup commit `8cc3dd4bce097fca41c5a8a0405a8c43ac604f98`.
No deletion or behavioural refactor was applied; no source/test/benchmark file changed. TD-047 and
TD-048 are recorded as `candidate`; TD-005/TD-034/TD-035/TD-036/TD-040 line references were
refreshed; all other TD statuses are unchanged. No waiver or re-stamp is needed. Auditor can proceed
with `/audit-cleanup`.
