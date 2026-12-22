# CLEANUP_ANSWERS

## Status

```text
Gate: cleanup-D51
Lifecycle: cleanup (TASKS.md)
Worktree: .worktrees/chore-d51
Branch: chore/d51
Branch base: 69bdf27 (D51 merge 15078dc + merge record 69bdf27)
Cleanup commit: b3e7916e650c36a342ff4c777fee8b1c88363d45
Verdict: READY
Benchmark: neutral — no re-stamp
Waiver: none
```

Gate: **post-merge cleanup of D51** (after the Round-104 feature PASS at `3137bbe`/`9a25311`,
implementation `092690a`, merge `15078dc`). Worktree `.worktrees/chore-d51`, branch `chore/d51`,
based on current `main` (`69bdf27`, which carries the D51 merge record and opens cleanup-D51).
`automation/workflow/gate-root.sh --status` reports `Gate: D51`, `Lifecycle: cleanup`, `Branch:
chore/d51`, `Worktree: /Users/marcinnisio/Repos/socius-engine/.worktrees/chore-d51`, `Contains
main: yes`, `Clean: yes`; `git merge-base --is-ancestor main HEAD` returns `rc=0` and `git merge
main` reports `Already up to date.`

The merged D51 diff (`15078dc^1..15078dc`, feature audited Round-104 PASS at `3137bbe`/`9a25311`)
implements improvised acts and declarative task conditions:

- T1/T2 improvised acts: `Improvise` action (`domain/actions.py`), `EventKind.ACTION`
  (`domain/enums.py`), `improv` write kind (`domain/writes.py`), prompt/hint/coercion and
  `attempted_action_type` diagnostic (`orchestrator/turn.py`, `domain/decision.py`), validation,
  cypher-leak pointer and in-transit refusal (`orchestrator/validators.py`,
  `orchestrator/gatekeeper.py`), `T17_improv_event` Event-only write
  (`graph/cypher/write/T17_improv_event.cypher`, `graph/writer.py`), neutral `OBSERVE` executor
  command (`orchestrator/executor.py`), and the D51 witness stimulus loop
  (`orchestrator/tick_engine.py`).
- T3 declarative conditions: closed `TaskCondition` DSL, formatter, legacy compiler and pure
  snapshot evaluator (`domain/conditions.py`), fixture-load reference validation and
  `TaskSeed.condition`/`effective_condition` (`domain/ontology.py`), seeded `condition_*` props
  (`graph/seed.py`), static read guards `T22..T25` and canonical writer dispatch
  (`graph/cypher/read/T22..T25`, `graph/writer.py`), and `tasks.cypher` condition fields.
- T4 unmet-condition visibility and refusal: `warunek:` rendering
  (`orchestrator/context_builder.py`), repairable `E_TASK_REQUIREMENT_UNMET` snapshot precheck
  (`orchestrator/validators.py`), commit-time condition backstop (`graph/writer.py`), and the
  `improv_commits`/`improv_degraded`/`cypher_leak_on_what`/`condition_refusal` metrics
  (`benchmarks/harness/metrics.py`, `benchmarks/harness/ab_external.py`).
- T5 evidence: new D51 unit/integration tests, updated D48 companions, mock summary re-stamp,
  manifest pair/eligibility and the recorded V3 base + treatment provider pair.

## Clarification / architect decisions

No source, test or benchmark edit is applied in this cleanup; the ambiguous/stale findings are
recorded as `candidate` and were **not** deleted or refactored. Because no deletion or refactor was
proposed, no approval-queue request was needed (same posture as cleanup-D45/D46/D48/D49/D50).

| Candidate | Decision | Rationale |
|---|---|---|
| TD-072 `src/socius_engine/graph/writer.py:660` | **candidate — not deleted** | D51 added `"what"` to the `_params` optional-binding tuple, but no Cypher template references `$what` (`rg -n '\$what\b' src/socius_engine/graph/cypher` is empty; `T17` uses `$summary`, and `params.update(action.params)` already supplies `what`). Same harmless-unused-binding class as TD-047/TD-061; source deletion deferred to explicit approval or the next code gate. |
| TD-073 `src/socius_engine/domain/conditions.py:202` | **candidate — not deleted** | Final `return None` in `evaluate_condition` is unreachable for a validated `TaskCondition` (closed four-member `kind` literal, every branch returns earlier); same defensive-fallback class as TD-033/TD-038. Source/type change outside docs-only cleanup. |
| TD-074 `src/socius_engine/orchestrator/validators.py:266-277` | **candidate — not changed** | `_cypher_leak_pointer` checks `getattr(action, "dialogue", "")` while the leak scan `_decision_text` scans `decision.dialogue` (and not `action.dialogue`); a leak only in `decision.dialogue` falls through to the `/rationale` default. Diagnostic pointer refinement belongs to a code gate. |
| TD-075 `src/socius_engine/graph/cypher/read/T21_delivery_guard.cypher` | **candidate — not deleted** | D51 made `CONDITION_TEMPLATE_BY_KIND` (T22..T25) the writer's canonical closure guard, so `T21_delivery_guard` now has no production caller in `src/`; the D51 contract explicitly retains it as the T21↔T23 equivalence reference (`TASKS.md:250`) and the integration/unit tests pin that equivalence. Removal needs an architect decision in a future code gate. |
| TD-055 `validators.py` `E_UNKNOWN_ACTION` hint | **done via merged D51** | `validators.py:322-325` now lists `MOVE_TO, SPEAK_TO, INTERACT_WITH, BEGIN_TASK, COMPLETE_TASK, WAIT, PAY_GOLD, IMPROVISE`, matching `KNOWN_ACTION_TYPES`; no cleanup edit needed. |
| TD-056 `validators.py:455-456` | **candidate — line refs refreshed** | Stale D41-T7 comment still present; comment-only `src/` edit remains deferred to the next code gate with TD-071. |
| TD-003, TD-005, TD-011, TD-030, TD-033, TD-034, TD-035, TD-036, TD-037, TD-039, TD-040, TD-044, TD-045, TD-046, TD-047, TD-048, TD-051, TD-052, TD-054, TD-057, TD-058, TD-059, TD-060, TD-061, TD-062, TD-063, TD-066, TD-067, TD-068, TD-069 | **line references refreshed only** | D51 shifted these lines in `turn.py`, `gatekeeper.py`, `validators.py`, `context_builder.py`, `tick_engine.py`, `executor.py`, `writer.py`, `seed.py`, `ontology.py`, `metrics.py`, `ab_external.py`; statuses stand. |
| TD-008, TD-010, TD-014, TD-015, TD-016, TD-022, TD-031, TD-032, TD-038, TD-041, TD-042, TD-043, TD-049, TD-050, TD-053, TD-064, TD-065, TD-070, TD-071 | **unchanged** | Prior decisions stand; none is touched by D51 or by this cleanup. |

## Removed / changed

- `docs/engineering/TECH_DEBT.md`: marked TD-055 **done** via merged D51; added TD-072..TD-075
  `candidate` rows; refreshed D51-shifted line references for the entries listed above; added the
  cleanup-D51 last-review section.
- `docs/engineering/CLEANUP_ANSWERS.md`: replaced the stale cleanup-D50 handoff with this
  cleanup-D51 review and READY evidence.
- **No source, test, benchmark, generated artefact, thesis/DOCX, contract (`TASKS.md`,
  `BACKLOG.md`), `README.md` or audit file changed.** The cleanup delta is register/evidence-only.

## Why safe

The cleanup delta is documentation-only: it changes no Python statement, runtime behaviour, test
expectation, schema, public API, dependency, Cypher query or benchmark artefact. `make audit`
reports both bench rows at `INFO ... only docs/artefacts changed since` (mock stamp
`092690a64f5a2852405620fbfd9bd247cc5dce45` stays valid; no re-stamp or waiver). TD-072..TD-075 are
recorded without touching code; existing tests continue to pin the D51 behaviour they describe.

## Tests / audit

Run in `.worktrees/chore-d51` on the cleanup tree. `.venv/bin` provides Python 3.11, ruff and
mypy.

| Command | Output |
|---|---|
| `git merge main` | `Already up to date.` (`rc=0`) |
| `.venv/bin/ruff check .` | `All checks passed!` (`rc=0`) |
| `.venv/bin/ruff format --check .` | `226 files already formatted` (`rc=0`) |
| `MYPY_CACHE_DIR=/tmp/d51-cleaner-mypy .venv/bin/mypy --strict src/socius_engine/domain src/socius_engine/graph src/socius_engine/orchestrator src/socius_engine/inference` | `Success: no issues found in 51 source files` (`rc=0`) |
| `env -u LLM_API_KEY -u LLM_SYSTEM2_API_KEY .venv/bin/python -m pytest tests/unit tests/contract tests/e2e -o addopts="" -q -p no:cacheprovider` | `1114 passed in 3.98s` (`rc=0`) |
| `UV_CACHE_DIR=.venv/.cache/uv make audit` | `audit: 0 fail, 1 warn, 8 info` (`rc=0`); WARN is the documented TD-010 DOCX checkout-mtime artefact; both bench rows `INFO bench stamped 092690a64f5a2852405620fbfd9bd247cc5dce45; only docs/artefacts changed since benchmarks/results/summary.csv` and `... benchmarks/results/ablations/summary.csv` |
| `git diff --check` | clean (`rc=0`) |

Environment notes: `vulture`, `deptry` and `pip-audit` are not installed in `.venv` or globally, so
they were not run; `rg`, AST/source inspection and reading of the merged D51 diff found every new
production symbol/helper referenced and no dead imports or unused new test helpers. No Python
statement changed relative to the audited D51 tree, so integration/concurrency were not re-run;
the Round-104 feature audit ran the same tree's `159 passed` integration and `6 passed`
concurrency suites green against real Neo4j and CI remains verifier.

## Remaining candidates

- TD-008 — `pytest` advisory, dev-only; needs a dependency gate.
- TD-010 — DOCX freshness WARN is an mtime check-design limitation (not a repo finding).
- TD-014 — `ScriptedAdapter.world_fixture_payload` (`scripted.py:265-270`) has no production
  caller/stale docstring; keep pending architect decision.
- TD-015 — `ScriptedAdapter._seed` / `_event_cursor` (`scripted.py:158,161,167,169`) write-only;
  keep pending architect decision.
- TD-022 — `gate-watch.ts:178` always-true `action !== "wait"` condition; candidate.
- TD-030 — `gatekeeper.py:347-348` incomplete `_current_location` docstring; candidate.
- TD-031 — `synthesizer.py:453-454` unreachable guard in private `_commit_outcome`; candidate.
- TD-032 — `tests/unit/test_d41_decision_contract.py:1-13` incomplete module header; candidate.
- TD-033 — `gatekeeper.py:344` unreachable final `E_UNSUPPORTED_KIND` fallback; candidate.
- TD-034 — `context_builder.py:215-222` `_authorised` now test-only; candidate.
- TD-035 — `turn.py:587` / `tick_engine.py:263` observation key uses random UUID tie-break;
  candidate.
- TD-036 — `context_builder.py:244-246` missing-`learned_tick` default differs from Cypher;
  candidate.
- TD-037 — `validators.py:73-78` unreachable secondary kind guard; candidate.
- TD-038 — `synthesizer.py:614` unreachable final `E_UNSUPPORTED_KIND` fallback; candidate.
- TD-040 — `synthesizer.py:470-509` / `writer.py:354-410` duplicated relationship-delta
  validation; candidate.
- TD-041 — `tests/integration/test_d39_character.py:199,314` unused `repo` local + tautological
  assert; candidate.
- TD-042 — `tests/integration/test_d39_character.py:1-7` incomplete module header; candidate.
- TD-043 — `graph/repository.py:225-236` + `read/neighbours_s2.cypher` dead reader; candidate.
- TD-044 — inline Cypher in `migrations.py`, `maintenance.py`, `seed.py` (`:185-461`),
  `orchestrator/conflict_suite.py` (`:93,103,109,119,148,201`); candidate.
- TD-045 — `gatekeeper.py:99,103,120-121` optional `dropped` sink silently discards drops;
  candidate.
- TD-046 — `validators.py:52-111,529-541` stale `E_PREDICATE_NOT_ALLOWED` hint / unused hint
  data; candidate.
- TD-047 — `writer.py:679` unused `"task_id"` optional binding in `_params`; candidate.
- TD-048 — `tick_engine.py:89,1079` / `day_clock.py:51,267` same-name `_OPEN_TASK_STATUSES`;
  candidate.
- TD-049 — `activation.py:235-247` unnamed need-gate/reason-threshold literals; candidate.
- TD-050 — `tests/integration/test_d46_ambient.py:141,154` unused `_repo2` + weak assert;
  candidate.
- TD-051 — `tick_engine.py:745-746` unreachable `gatekeeper is None` guard in `_ambient_beat`;
  candidate.
- TD-052 — `ontology.py:314-324` / `writer.py:412-439` duplicated `AmbientBeat` validation;
  candidate.
- TD-053 — `synthesizer.py:362-363` unreachable-false `fresh is not None` guard; candidate.
- TD-054 — `synthesizer.py:309-335` / `tick_engine.py:1073-1091` duplicated `open_tasks` reader;
  candidate.
- TD-056 — `validators.py:455-456` stale D41-T7 comment; candidate.
- TD-057 — `validators.py:497-527` / `gatekeeper.py:293-323` duplicated `PAY_GOLD` preconditions;
  candidate.
- TD-058 — `executor.py:44,54,87-92` `ActionExecutor._move_routes` never cleared; candidate.
- TD-059 — `tick_engine.py:462-463` unreachable `gatekeeper is None` guard in `_arrival_pass`;
  candidate.
- TD-060 — `tick_engine.py:566-573,802-809,945-952,1093-1100` four duplicated `_*_gatekeeper`
  helpers; candidate.
- TD-061 — `writer.py:684-687` unreferenced `arrival_tick`/`from_key` optional bindings; candidate.
- TD-062 — `tick_engine.py:531-542` / `writer.py:649` arrival Event `source` defaults to `"llm"`;
  candidate.
- TD-063 — `validators.py:399-410` / `gatekeeper.py:147-155` duplicated in-transit precheck;
  candidate.
- TD-064 — `tools/prompt_manifest.py:60` `DEFAULT_CONTEXT_BUDGET` duplicates `S1_BUDGET`;
  candidate.
- TD-065 — `benchmarks/harness/ab_external.py:226-285` `_UsageMeter` extra pass-throughs;
  candidate.
- TD-066 — `ab_external.py:1017-1019` / `metrics.py:1802-1804` `_logical_arm_group` duplicates
  `_arm_group`; candidate.
- TD-067 — `metrics.py:1883-1885` `_merge_counts` duplicates `_merge_histogram`; candidate.
- TD-068 — `ab_external.py:1306-1323` `assemble_matrix` unused `retry_attempts`; candidate.
- TD-069 — `metrics.py:969-1016,1447-1524` duplicated CONNECTS/`travel_ticks` parsing; candidate.
- TD-070 — `tests/unit/test_d50_dialogue.py:136-137` `_ctx` dead non-`barris` branch; candidate.
- TD-071 — `src/socius_engine/simulation/scripted_inference.py:23-24` stale repeat-threshold
  comment; candidate.
- TD-072 — `writer.py:660` unused `"what"` optional binding in `_params`; candidate.
- TD-073 — `conditions.py:202` unreachable final `return None` in `evaluate_condition`; candidate.
- TD-074 — `validators.py:266-277` `_cypher_leak_pointer` checks `action.dialogue` while the leak
  scan checks `decision.dialogue`; candidate.
- TD-075 — `read/T21_delivery_guard.cypher` now test-only, retained by the D51 contract;
  candidate.

## Handoff

CLEANUP READY — commit b3e7916e650c36a342ff4c777fee8b1c88363d45 (evidence SHA recorded in the follow-up commit); audit against TECH_DEBT.md and CLEANUP_ANSWERS.md.
