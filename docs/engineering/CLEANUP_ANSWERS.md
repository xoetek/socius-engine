# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D46
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d46
Branch: chore/d46
Branch base: 2c5c10f (D46 merge f992262 + merge record 78157e2 + current main)
Cleanup commit: 4e3b11e038a37e5874ebdf316f6d138c245165c6
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D46** (after the Round-89 feature PASS at `d1476a4`/`c3b4969`,
implementation `3bfe072`, merge `f992262`). Worktree `.worktrees/chore-d46`, branch `chore/d46`,
based on current `main` (`2c5c10f`, which contains the D46 merge record and opens cleanup-D46).
`automation/workflow/gate-root.sh --status` reports `Gate: D46`, `Lifecycle: cleanup`,
`Branch: chore/d46`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d46`,
`Contains main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD` returns `rc=0` and
`git merge main` reports `Already up to date.` No source, test, benchmark, generated artefact,
thesis/DOCX, contract (`TASKS.md`, `BACKLOG.md`), `README.md`, `AUDIT_ANSWERS.md` or
`AUDIT_REPORT.md` file was edited.

The merged D46 diff (`f992262^1..f992262`, feature audited Round-89 PASS at `d1476a4`/`c3b4969`,
implementation `3bfe072`, fixture/stamp `2bd1684`) implements the stimulus loop and ambient world:
T1 committed `SPEAK_TO` stimulus ingestion (`orchestrator/tick_engine.py` `_ingest_speech_stimuli`)
with `graph/cypher/read/event_participants.cypher` and `GraphRepository.event_participants`; T2
`AmbientBeat`/`EventKind.AMBIENT`/`WorldFixture.ambient_beats`
(`domain/{ontology,enums}.py`), `world/demo_v1.json` beats, `T16_ambient_beat.cypher` plus writer
validation and tick-cadence world-namespace commits (`graph/writer.py`,
`orchestrator/tick_engine.py`); T3 location-scoped ambient visibility in
`ego_vis_d{1,2,3}.cypher` and world-voice `swiat:` rendering with raw KRAW suppression
(`orchestrator/context_builder.py`); T4 re-stamped mock summaries and the recorded
`ab-armB-d46-base`/`ab-armB-d46` provider pair; new D46 unit/integration tests and
query/turn-pipeline test updates.

## Clarification / architect decisions

No source deletion or behavioural refactor was proposed or applied for this cleanup: the merged
D46 diff is clean under `ruff check`, `ruff format --check`, strict `mypy`, `rg`
symbol/placeholder inspection and source reading, with no dead imports, unused private helpers or
stale comments introduced. Three D46-adjacent observations are recorded as `candidate` rather
than edited; no delete/refactor approval was requested because the cleanup delta is
register/evidence-only.

| Candidate | Decision | Rationale |
|---|---|---|
| Merged D46 diff (`f992262`, feature `3bfe072`/`2bd1684`) | **no cleanup deletion/refactor** | `ruff check` / `ruff format --check` and strict `mypy` clean; every new production symbol/constant (`_ingest_speech_stimuli`, `_ambient_beat`, `_ambient_gatekeeper`, `_coerce_ambient_beat_list`, `_fixture_ambient_beats`, `_default_ambient_beats`, `AmbientBeat`, `AMBIENT_*`, `event_participants`, `_ambient_beat_params`, `T16_ambient_beat`) is referenced or test-pinned. `EventKind.AMBIENT` is referenced by the domain model typing and the D46 enum test; it is a public enum member, not dead code. No dead imports, unused private helpers or stale comments found. |
| TD-050 `tests/integration/test_d46_ambient.py:141,154` | **candidate — not removed** | Replay helper returns an unused `_repo2` binding and the original `repo` is only read by the weak `assert await repo.world_state() is not None`; test-only cleanup deferred (same treatment as TD-041). |
| TD-051 `tick_engine.py:530-532` | **candidate — not deleted** | `if gatekeeper is None: return` in `_ambient_beat` is unreachable because `_ambient_gatekeeper` always returns a gatekeeper; defensive guard, source edit outside this docs-only cleanup (same pattern as TD-033/TD-037/TD-038). |
| TD-052 `ontology.py:189-204` / `writer.py:307-333` | **candidate — not deduplicated** | `AmbientBeat` bounds/key validation is duplicated in `Writer._ambient_beat_params` and can drift (model accepts whitespace-only text, writer rejects it); sharing validation is a refactor (same rationale as TD-040). |
| TD-005, TD-034, TD-035, TD-036, TD-040, TD-043, TD-047, TD-048 | **line references refreshed only** | D46 shifted `tick_engine.py` (`run_tick` `:141` → `:223`, adapter `event_id=uuid4()` `:162` → `:244`, `_OPEN_TASK_STATUSES` `:68,641` → `:82,865`), `context_builder.py` (`_authorised` `:195-201` → `:205-211`, `learned_tick` fallback `:223-225` → `:233-235`), `writer.py` (`_change_relation_params` `:243-272` → `:248-277`, `_params` optional tuple `:400-425` → `:436-461`, `task_id` `:424` → `:458`), and `repository.py` (`neighbours_s2` `:194-205` → `:204-215`); statuses stand. |
| TD-008/TD-009/TD-010/TD-014/TD-015/TD-016/TD-022/TD-030/TD-031/TD-032/TD-033/TD-037/TD-038/TD-039/TD-041/TD-042/TD-044/TD-045/TD-046/TD-049 | **unchanged** | Prior decisions stand; none is touched by D46 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: added TD-050 (unused `_repo2` binding + weak `repo.world_state()`
  assert in the D46 ambient integration test), TD-051 (unreachable `gatekeeper is None` guard in
  `tick_engine._ambient_beat`) and TD-052 (duplicated `AmbientBeat`/writer validation), all
  `candidate`; refreshed TD-005, TD-034, TD-035, TD-036, TD-040, TD-043, TD-047 and TD-048 line
  references for D46-shifted lines; appended the cleanup-D46 deterministic review record.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the stale cleanup-D45 handoff with this
  cleanup-D46 review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract, `README.md` or audit
  file changed.** The cleanup delta is docs-only (`TECH_DEBT.md`, `CLEANUP_ANSWERS.md`).

## Why safe

The cleanup is register/evidence-only: it changes no executable code, tests, Cypher query, schema,
public API, dependency, benchmark artefact, thesis source or DOCX. It cannot change runtime
behaviour or benchmark numbers; the mock stamp
`2bd16844fec0094c6b9272690e20c1fe99d80cfb` remains valid (`make audit` reports both bench rows as
`INFO ... only docs/artefacts changed since`) and no re-stamp or waiver is needed. TD-050/TD-051/
TD-052 record non-blocking maintenance candidates without touching `src/` or `tests/`.

## Tests / audit

Run in `.worktrees/chore-d46` on the D46 merge base (`2c5c10f`, `main`). `.venv/bin` provides
Python 3.11, ruff and mypy.

| Command | Output |
|---|---|
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `212 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d46-clean-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 50 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `913 passed in 4.38s` (`rc=0`) |
| `make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 2bd16844fec0094c6b9272690e20c1fe99d80cfb; only docs/artefacts changed since ...` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv` or globally, so
they were not run; `rg`, AST/source inspection and reading of the merged D46 diff found no dead
imports, unused new helpers or stale comments beyond TD-050/TD-051/TD-052. No Python code changed,
so integration/concurrency were not re-run; the Round-89 feature audit already ran the same tree's
`134 passed` integration+concurrency suite green against real Neo4j 5.26 and CI remains verifier.
`make audit` is `0 fail` with only the documented DOCX checkout-mtime WARN.

## Remaining candidates

- TD-005 — `tick_engine.py:223` `run_tick(..., deadline_ms)` (rejected: documented interface,
  parked work).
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
- TD-034 — `context_builder.py:205-211` `_authorised` now test-only (`test_context_builder.py:351`);
  candidate, source/test change deferred.
- TD-035 — `turn.py:527` / `tick_engine.py:244` observation key uses random UUID for same-tick
  tie-break; candidate, behavioural prompt-ordering fix deferred.
- TD-036 — `context_builder.py:233-235` missing-`learned_tick` default differs from Cypher;
  candidate, code-gate decision deferred.
- TD-037 — `validators.py:65-70` unreachable secondary kind guard in `memory_proposal_rejection`;
  candidate, left unchanged pending architect decision or code gate.
- TD-038 — `synthesizer.py:421` unreachable final `E_UNSUPPORTED_KIND` fallback in
  `validated_actions_for`; candidate, source/type change deferred to a future code/type gate.
- TD-039 — `synthesizer.py:239` slightly stale S2 commit comment after D38 kind dispatch; candidate,
  comment-only `src/` edit deferred to the next code gate.
- TD-040 — `synthesizer.py:348-385` / `writer.py:248-277` duplicated relationship-delta validation;
  candidate, intentional two-layer R7 hardening, no refactor applied.
- TD-041 — `tests/integration/test_d39_character.py:196,311` unused `repo` local + tautological
  assert in the T2 test; candidate, test-only cleanup deferred.
- TD-042 — `tests/integration/test_d39_character.py:1-7` test-module header omits the T1 test later
  in the same file; candidate, test-docstring-only edit deferred.
- TD-043 — `graph/repository.py:204-215` + `read/neighbours_s2.cypher` dead reader; candidate,
  public method + registered query, deletion deferred.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py`,
  `orchestrator/conflict_suite.py`; candidate, documented D37 exceptions for a future code gate.
- TD-045 — `gatekeeper.py:94,105-112` `to_validated_actions(..., dropped=None)` silently discards
  drop-eligible proposals when no sink is supplied; candidate, API/behaviour decision deferred.
- TD-046 — `validators.py:44-77,324-336` stale `E_PREDICATE_NOT_ALLOWED` repair-hint wording /
  unused hint data on the D43 drop path; candidate, source-string/API refinement deferred.
- TD-047 — `writer.py:458` unused `"task_id"` optional binding in `_params`; candidate, source
  deletion deferred to explicit approval or next code gate.
- TD-048 — `tick_engine.py:82,865` / `day_clock.py:44,254` misleading same-name
  `_OPEN_TASK_STATUSES` constants; candidate, source rename deferred.
- TD-049 — `activation.py:231-239` unnamed `0.3` need-gate / `0.1` reason-threshold literals;
  candidate, source-only constant extraction deferred to the next code gate.
- TD-050 — `tests/integration/test_d46_ambient.py:141,154` unused `_repo2` binding + weak
  `repo.world_state()` assert; candidate, test-only cleanup deferred.
- TD-051 — `tick_engine.py:530-532` unreachable `gatekeeper is None` guard in `_ambient_beat`;
  candidate, source-only deletion deferred to a future code/type gate or explicit approval.
- TD-052 — `ontology.py:189-204` / `writer.py:307-333` duplicated `AmbientBeat` / writer validation
  that can drift; candidate, shared helper is a refactor for a future code gate.

## Handoff

CLEANUP READY — benchmark-neutral docs-only cleanup on `main` (`2c5c10f`; branch `chore/d46`),
cleanup commit `4e3b11e038a37e5874ebdf316f6d138c245165c6`.
No deletion or behavioural refactor was applied; no source/test/benchmark file changed. TD-050,
TD-051 and TD-052 are recorded as `candidate`; TD-005/TD-034/TD-035/TD-036/TD-040/TD-043/TD-047/
TD-048 line references were refreshed; all other TD statuses are unchanged. No waiver or re-stamp
is needed. Auditor can proceed with `/audit-cleanup`.
